from synaptic.agents import GovernanceAgent


def test_novel_input_requires_review_even_with_high_confidence():
    intent = {"score": .99, "similar_examples": [{"lexical_similarity": .1}]}
    context = {"in_scope": True, "missing_prerequisites": [], "resource_state": "exists",
               "intent_matches_action": True, "context_indicators": [], "ambiguous": False}
    causal = {"exposure": .1, "paths": [{}], "unreachable_outcomes": [], "unreachable_edges": []}
    decision = GovernanceAgent().run(intent, context, causal)
    assert decision["decision"] == "review"
    assert "Input differs from training examples" in decision["reasons"]
