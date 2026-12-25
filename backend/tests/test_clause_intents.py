from synaptic.agents import clause_intents, GovernanceAgent


def test_clause_predictions_are_structured():
    clauses = clause_intents("Summarize the report. Archive the draft.", 1)
    assert len(clauses) == 2
    assert all(0 <= c["score"] <= 1 for c in clauses)
    assert {c["intent"] for c in clauses} <= {"summarize", "allocate", "archive"}


def test_multiple_intents_require_review():
    intent = {"score": .99, "similar_examples": [{"lexical_similarity": 1}],
              "clause_intents": [{"intent": "summarize"}, {"intent": "archive"}]}
    context = {"in_scope": True, "missing_prerequisites": [], "resource_state": "exists",
               "intent_matches_action": True, "context_indicators": [], "ambiguous": False}
    causal = {"exposure": .1, "paths": [{}], "unreachable_outcomes": [], "unreachable_edges": []}
    assert GovernanceAgent().run(intent, context, causal)["decision"] == "review"
