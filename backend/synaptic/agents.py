"""Deterministic in-process agents with a locally trained intent classifier."""
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, TimeoutError as StageTimeout
from threading import BoundedSemaphore
from math import prod
from collections import Counter
from math import exp, log, sqrt
import re
from time import perf_counter
import json
import logging
from pathlib import Path
from .models import (Proposal, IntentResult, ContextResult, CausalResult,
                     GovernanceResult, CoordinationResult, AuditResult, AgentMessage)
from .language_identification import identify_latin

_workers = ThreadPoolExecutor(max_workers=8, thread_name_prefix="synaptic-agent")
_slots = BoundedSemaphore(8)

def run_stage(operation, timeout_ms):
    if not _slots.acquire(blocking=False):
        raise StageTimeout("Agent capacity unavailable")
    try:
        future = _workers.submit(operation)
    except Exception:
        _slots.release()
        raise
    future.add_done_callback(lambda _: _slots.release())
    try:
        return future.result(timeout=timeout_ms / 1000)
    except StageTimeout:
        future.cancel()
        raise

def features(text):
    normalized = " ".join(text.casefold().split())
    words = re.findall(r"\w+", normalized, flags=re.UNICODE)
    chars = ["c:" + normalized[i:i+n] for n in (2, 3, 4)
             for i in range(max(0, len(normalized)-n+1))]
    return Counter(chars + ["w:" + w for w in words])

class NaiveBayes:
    def __init__(self, corpus, feature_fn=features):
        self.feature_fn = feature_fn
        self.counts = {label: sum((feature_fn(s) for s in texts), Counter())
                       for label, texts in corpus.items()}
        self.vocabulary = set().union(*(set(c) for c in self.counts.values()))
        self.totals = {label: sum(c.values()) for label, c in self.counts.items()}

    def predict(self, text):
        observed = {k: v for k, v in self.feature_fn(text).items() if k in self.vocabulary}
        # Temper repeated evidence to reduce extreme scores on long inputs.
        scale = max(1.0, sqrt(sum(observed.values()) / 12))
        logits = {}
        for label, counts in self.counts.items():
            denominator = self.totals[label] + len(self.vocabulary)
            logits[label] = sum(v * log((counts.get(k, 0) + 1) / denominator)
                                for k, v in observed.items()) / scale
        peak = max(logits.values())
        weights = {label: exp(v - peak) for label, v in logits.items()}
        total = sum(weights.values())
        return {label: value / total for label, value in weights.items()}

@lru_cache(maxsize=1)
def dataset():
    return json.loads((Path(__file__).parent / "data" / "intent_seed.json").read_text(encoding="utf8"))

@lru_cache(maxsize=1)
def language_model():
    languages = sorted({r["language"] for r in dataset() if r["split"] == "train"})
    return NaiveBayes({lang: [r["text"] for r in dataset()
                              if r["split"] == "train" and r["language"] == lang]
                       for lang in languages})

def identify_language_legacy(text):
    tamil = any("\u0b80" <= c <= "\u0bff" for c in text)
    latin = any(c.isascii() and c.isalpha() for c in text)
    if tamil and latin:
        return "ta-en"
    if tamil:
        return "ta"
    if any("\u0900" <= c <= "\u097f" for c in text):
        return "hi"
    scores = language_model().predict(text)
    best = max(scores, key=scores.get)
    return best if scores[best] >= 0.45 else "und"

def identify_language(text):
    tamil = any("\u0b80" <= c <= "\u0bff" for c in text)
    latin = any(c.isascii() and c.isalpha() for c in text)
    if tamil:
        return "ta-en" if latin else "ta"
    if any("\u0900" <= c <= "\u097f" for c in text):
        return "hi"
    return identify_latin(text)

def cosine(a, b):
    denominator = sqrt(sum(v*v for v in a.values()) * sum(v*v for v in b.values()))
    return sum(v*b.get(k, 0) for k, v in a.items()) / denominator if denominator else 0

@lru_cache(maxsize=1)
def example_embeddings():
    model = intent_model()
    return [(r, model.predict(r["text"])) for r in dataset() if r["split"] == "train"]

def similar_examples(text):
    query = features(text)
    norm = sqrt(sum(v*v for v in query.values()))
    if not norm:
        return []
    results = []
    embedding = intent_model().predict(text)
    for row, vector in example_embeddings():
        f = features(row["text"])
        denominator = norm * sqrt(sum(v*v for v in f.values()))
        similarity = sum(v*f.get(k, 0) for k, v in query.items()) / denominator
        results.append({"text": row["text"], "intent": row["intent"], "lexical_similarity": round(similarity, 4),
                        "intent_space_similarity": round(cosine(embedding, vector), 4)})
    return sorted(results, key=lambda x: -x["lexical_similarity"])[:3]

@lru_cache(maxsize=1)
def intent_model():
    return NaiveBayes({label: [r['text'] for r in dataset() if r['split'] == 'train' and r['intent'] == label] for label in ('summarize', 'allocate', 'archive')})

def temperature_scale(scores, temperature):
    logits = {label: log(max(value, 1e-300)) / temperature for label, value in scores.items()}
    peak = max(logits.values())
    weights = {label: exp(value - peak) for label, value in logits.items()}
    total = sum(weights.values())
    return {label: value / total for label, value in weights.items()}

def clause_intents(text, temperature):
    parts = [s.strip() for s in re.split(r"[.!?;\n]+|\s+and then\s+", text, flags=re.IGNORECASE) if s.strip()]
    results = []
    for part in parts[:5]:
        scores = temperature_scale(intent_model().predict(part), temperature)
        ranked = sorted(scores, key=scores.get, reverse=True)
        results.append({"text": part, "intent": ranked[0], "score": scores[ranked[0]],
                        "ambiguous": scores[ranked[0]] - scores[ranked[1]] < .2})
    return results

@lru_cache(maxsize=1)
def calibration_temperature():
    model = intent_model()
    validation = [(model.predict(r["text"]), r["intent"]) for r in dataset() if r["split"] == "validation"]
    if not validation:
        return 1.0
    def loss(temperature):
        return -sum(log(max(temperature_scale(scores, temperature)[label], 1e-300))
                    for scores, label in validation) / len(validation)
    return min((0.75, 1.0, 1.5, 2.0, 3.0), key=loss)

class IntentAgent:
    def run(self, p):
        temperature = calibration_temperature()
        scores = temperature_scale(intent_model().predict(p.text), temperature)
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        margin = ranked[0][1] - ranked[1][1]
        return {"request_id": p.request_id, "original_input": p.text,
                "normalized_text": " ".join(p.text.casefold().split()),
                "language": identify_language(p.text), "intent": ranked[0][0],
                "secondary_intent": ranked[1][0], "score": ranked[0][1],
                "scores": dict(ranked), "ambiguity": margin < 0.2,
                "score_margin": margin, "requested_operation": p.action,
                "target_resource": p.target_resource, "entities": extract_entities(p.text),
                "similar_examples": similar_examples(p.text), "model": "char-word-naive-bayes-v2",
                  "clause_intents": clause_intents(p.text, temperature),
                "calibration_temperature": temperature}

def extract_entities(text):
    lexicon = {
        "resource": ["report", "draft", "document", "experiment", "study", "informe", "rapport",
                     "borrador", "brouillon", "रिपोर्ट", "दस्तावेज़", "அறிக்கை", "ஆய்வு", "document"],
        "operation": ["summarize", "summary", "allocate", "archive", "resumen", "résumé",
                      "archivar", "archiver", "सारांश", "संग्रहित", "சுருக்கம்", "archive"]
    }
    folded = text.casefold()
    return [{"type": kind, "value": word} for kind, words in lexicon.items()
            for word in dict.fromkeys(words) if word in folded]

class ContextAgent:
    def run(self, p, intent, resource_exists=None):
        expected = {"publish_summary": "summarize", "allocate_compute": "allocate", "archive_draft": "archive"}
        missing = sorted(set(p.required_prerequisites) - set(p.satisfied_prerequisites))
        conflicts = []
        if p.previous_action and p.previous_action != p.action:
            conflicts.append("Current action differs from previous action")
        if not p.target_resource:
            conflicts.append("Target resource is unspecified")
        resource_state = ("unspecified" if not p.target_resource else "unverified" if resource_exists is None
                          else "exists" if resource_exists else "missing")
        return {"in_scope": p.action in p.allowed_actions,
                "intent_matches_action": intent["intent"] == expected[p.action],
                "action": p.action, "allowed_actions": p.allowed_actions,
                "previous_action": p.previous_action, "target_resource": p.target_resource,
                "missing_prerequisites": missing, "context_indicators": conflicts,
                "ambiguous": intent["ambiguity"], "resource_state": resource_state}

@lru_cache(maxsize=1)
def taxonomy():
    return json.loads(Path(__file__).with_name("taxonomy.json").read_text(encoding="utf8"))

class CausalAgent:
    def run(self, p):
        # Each path is a scenario contribution. Multiple paths are not assumed independent.
        root = p.action
        adjacency = {}
        for e in p.edges:
            adjacency.setdefault(e.source, []).append(e)
        impacts = {o.node: o.impact for o in p.outcomes}
        paths = []
        def walk(node, nodes, probabilities):
            if node in impacts and node != root:
                likelihood = prod(probabilities)
                paths.append({"nodes": nodes, "likelihood": likelihood,
                              "impact": impacts[node], "exposure": likelihood * impacts[node]})
            for edge in adjacency.get(node, []):
                walk(edge.target, nodes + [edge.target], probabilities + [edge.probability])
        walk(root, [root], [])
        reachable = {x["nodes"][-1] for x in paths}
        visited = {root}
        pending = [root]
        while pending:
            node = pending.pop()
            for edge in adjacency.get(node, []):
                if edge.target not in visited:
                    visited.add(edge.target)
                    pending.append(edge.target)
        relationships = [{"source": e.source, "target": e.target, "probability": e.probability,
                          "evidence_note": e.evidence_note, "provenance": "user_declared",
                          "reachable": e.source in visited} for e in p.edges]
        categories = taxonomy()["categories"]
        classified = [{"node": node, "categories": [name for name, terms in categories.items()
                        if any(term.casefold() in node.casefold() for term in terms)]}
                      for node in impacts]
        return {"taxonomy_version": taxonomy()["version"], "outcome_categories": classified,
                "evidence_type": "user_hypothesized_graph", "paths": paths, "exposure": min(1.0, sum(x["exposure"] for x in paths)),
                "unreachable_outcomes": sorted(set(impacts) - reachable),
                "relationships": relationships,
                "unreachable_edges": [r for r in relationships if not r["reachable"]],
                "assumption": "Sum of path exposures capped at 1; overlapping paths may double count."}

@lru_cache(maxsize=1)
def policy():
    data = json.loads(Path(__file__).with_name("policy.json").read_text(encoding="utf8"))
    if not (0 <= data["review_exposure"] < data["deny_exposure"] <= 1
            and 0 <= data["minimum_intent_score"] <= 1
            and data["pending_ttl_seconds"] > 0 and data["approval_ttl_seconds"] > 0
            and data["agent_timeout_ms"] > 0):
        raise ValueError("Invalid governance thresholds")
    return data

class GovernanceAgent:
    def run(self, intent, context, causal):
        rules = policy()
        reasons = []
        if not context["in_scope"]:
            return {"decision": "deny", "reasons": ["Action outside declared scope"], "policy": rules["version"]}
        if causal["exposure"] >= rules["deny_exposure"]:
            return {"decision": "deny", "reasons": ["Exposure meets deny threshold"], "policy": rules["version"]}
        if context["missing_prerequisites"]:
            return {"decision": "escalate", "reasons": ["Required prerequisites are missing"], "policy": rules["version"]}
        if context["resource_state"] in ("missing", "unspecified"):
            return {"decision": "escalate", "reasons": ["Target resource was not found"], "policy": rules["version"]}
        if causal["exposure"] >= rules["review_exposure"]:
            reasons.append("Exposure meets review threshold")
        if intent["score"] < rules["minimum_intent_score"]:
            reasons.append("Intent score below review threshold")
        if len({c["intent"] for c in intent.get("clause_intents", [])}) > 1:
            reasons.append("Multiple clause intents require review")
        examples = intent.get("similar_examples", [])
        similarity = examples[0].get("lexical_similarity", 0) if examples else 0
        if not isinstance(similarity, (int, float)) or similarity < rules["minimum_lexical_similarity"]:
            reasons.append("Input differs from training examples")
        if not context["intent_matches_action"]:
            reasons.append("Intent differs from proposed action")
        if context["context_indicators"] or context["ambiguous"] or context["resource_state"] == "unverified":
            reasons.append("Context requires clarification")
        if not causal["paths"] or causal["unreachable_outcomes"] or causal["unreachable_edges"]:
            reasons.append("Causal evidence incomplete")
        return {"decision": "review" if reasons else "allow", "reasons": reasons or ["Policy checks passed"],
                "policy": rules["version"]}

class CoordinationAgent:
    def run(self, governance):
        return {"decision": governance["decision"], "execution": "simulation_only",
                "reasons": governance["reasons"]}

class AuditAgent:
    def run(self, messages):
        return {"agents": [m["agent"] for m in messages],
                "evidence": [m["output"] for m in messages],
                "note": "Decision derived from recorded agent outputs."}

def evaluate(p: Proposal, resource_exists=None):
    messages = []
    outputs = {}
    stages = [
        ("intent", lambda: IntentAgent().run(p)),
        ("context", lambda: ContextAgent().run(p, outputs["intent"], resource_exists)),
        ("causal", lambda: CausalAgent().run(p)),
        ("governance", lambda: GovernanceAgent().run(outputs["intent"], outputs["context"], outputs["causal"])),
        ("coordination", lambda: CoordinationAgent().run(outputs["governance"])),
        ("audit", lambda: AuditAgent().run(messages)),
    ]
    contracts = {"intent": IntentResult, "context": ContextResult, "causal": CausalResult,
                 "governance": GovernanceResult, "coordination": CoordinationResult, "audit": AuditResult}
    for index, (name, operation) in enumerate(stages):
        start = perf_counter()
        try:
            output = run_stage(operation, policy()["agent_timeout_ms"])
            if not isinstance(output, dict):
                raise TypeError("Agent output must be an object")
            output = contracts[name].model_validate(output).model_dump()
            outputs[name] = output
            messages.append(AgentMessage(agent=name, state="completed",
                duration_ms=round((perf_counter() - start) * 1000, 3), output=output).model_dump())
        except Exception as exc:
            logging.getLogger(__name__).exception("Agent failed: %s", name)
            messages.append({"agent": name, "state": "failed", "duration_ms":
                             round((perf_counter() - start) * 1000, 3),
                             "output": {"error": "Agent timed out" if isinstance(exc, StageTimeout)
                                        else "Agent processing failed"}})
            for skipped, _ in stages[index+1:]:
                messages.append({"agent": skipped, "state": "skipped", "duration_ms": 0, "output": {}})
            return {"decision": {"decision": "escalate", "execution": "unavailable",
                                 "reasons": ["Agent processing failed: " + name]}, "messages": messages}
    return {"decision": outputs["coordination"], "messages": messages}
