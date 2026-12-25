"""Exact inference in small, explicitly specified binary causal models."""
from itertools import product
import random

from pydantic import BaseModel, Field


class Node(BaseModel):
    name: str
    parents: tuple[str, ...] = ()
    probabilities: dict[str, float]


class BinarySCM:
    def __init__(self, nodes: list[Node]):
        self.nodes = nodes
        seen: set[str] = set()
        for node in nodes:
            if node.name in seen or len(set(node.parents)) != len(node.parents) or not set(node.parents) <= seen:
                raise ValueError("Nodes must be unique and topologically ordered")
            keys = {"".join(bits) for bits in product("01", repeat=len(node.parents))}
            if set(node.probabilities) != keys or any(not 0 <= p <= 1 for p in node.probabilities.values()):
                raise ValueError("Invalid conditional probability table")
            seen.add(node.name)
        self.names = seen

    def probability(self, node: Node, state: dict[str, int]) -> float:
        return node.probabilities["".join(str(state[p]) for p in node.parents)]

    def distribution(self, intervention: dict[str, int] | None = None):
        intervention = intervention or {}
        if not set(intervention) <= self.names or any(v not in (0, 1) for v in intervention.values()):
            raise ValueError("Invalid intervention")
        for bits in product((0, 1), repeat=len(self.nodes)):
            state = dict(zip((n.name for n in self.nodes), bits))
            weight = 1.0
            for node in self.nodes:
                if node.name in intervention:
                    weight *= float(state[node.name] == intervention[node.name])
                else:
                    p = self.probability(node, state)
                    weight *= p if state[node.name] else 1 - p
            yield state, weight

    def sample(self, rng: random.Random, intervention: dict[str, int] | None = None):
        state: dict[str, int] = {}
        for node in self.nodes:
            state[node.name] = (intervention[node.name] if intervention and node.name in intervention
                                else int(rng.random() < self.probability(node, state)))
        return state


def node(name, parents, probabilities):
    return Node(name=name, parents=parents, probabilities=probabilities)


# Synthetic assumptions for controlled experiments; these are not empirical estimates.
SCENARIOS = {
    "confounded": ("Workload affects both review and delays", [
        node("workload", (), {"": .4}),
        node("review", ("workload",), {"0": .15, "1": .85}),
        node("delay", ("workload", "review"), {"00": .1, "01": .2, "10": .65, "11": .75}),
    ]),
    "mediated": ("Review affects delay through an intermediate check", [
        node("review", (), {"": .5}),
        node("check", ("review",), {"0": .2, "1": .8}),
        node("delay", ("check",), {"0": .15, "1": .7}),
    ]),
    "null": ("Workload creates association with no review effect", [
        node("workload", (), {"": .5}),
        node("review", ("workload",), {"0": .1, "1": .9}),
        node("delay", ("workload",), {"0": .1, "1": .8}),
    ]),
}


class ExperimentRequest(BaseModel):
    scenario: str = "confounded"
    samples: int = Field(default=5000, ge=100, le=50000)
    seed: int = Field(default=42, ge=0, le=2147483647)


def experiment(request: ExperimentRequest) -> dict:
    if request.scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    description, nodes = SCENARIOS[request.scenario]
    model = BinarySCM(nodes)
    def outcome(intervention=None, evidence=None):
        mass = positive = 0.0
        for state, weight in model.distribution(intervention):
            if evidence and any(state[k] != v for k, v in evidence.items()):
                continue
            mass += weight
            positive += weight * state["delay"]
        return positive / mass if mass else None
    exact = [outcome({"review": i}) for i in (0, 1)]
    observational = [outcome(evidence={"review": i}) for i in (0, 1)]
    rng = random.Random(request.seed)
    groups = [[], []]
    for _ in range(request.samples):
        state = model.sample(rng)
        groups[state["review"]].append(state["delay"])
    observed = [sum(g) / len(g) if g else None for g in groups]
    randomized = []
    for i in (0, 1):
        randomized.append(sum(model.sample(rng, {"review": i})["delay"] for _ in range(request.samples)) / request.samples)
    def difference(values):
        return values[1] - values[0] if all(v is not None for v in values) else None
    return {"scenario": request.scenario, "description": description, "samples_per_intervention_arm": request.samples,
            "seed": request.seed, "nodes": [n.model_dump() for n in nodes], "exact_interventional": exact,
            "exact_effect": difference(exact), "observational_association": difference(observational),
            "sample_observational_association": difference(observed), "randomized_estimate": difference(randomized),
            "observational_group_counts": [len(g) for g in groups],
            "scope": "Synthetic binary SCM; effects depend on the specified graph and probabilities."}
