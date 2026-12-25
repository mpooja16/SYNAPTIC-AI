"""Compose remote research evidence with coordinator-owned governance."""
from .agents import ContextAgent, GovernanceAgent, CoordinationAgent, AuditAgent
from .models import Proposal, IntentResult, CausalResult


def coordinate(proposal, resource_exists, intent, causal, intent_ms, causal_ms):
    p = Proposal.model_validate(proposal)
    intent = IntentResult.model_validate(intent).model_dump()
    causal = CausalResult.model_validate(causal).model_dump()
    if intent["request_id"] != p.request_id or intent["original_input"] != p.text or intent["requested_operation"] != p.action:
        raise ValueError("Intent evidence does not match proposal")
    messages = []
    def record(name, output, duration=0):
        messages.append({"agent": name, "state": "completed", "duration_ms": duration, "output": output})
    record("intent", intent, intent_ms)
    context = ContextAgent().run(p, intent, resource_exists)
    record("context", context)
    record("causal", causal, causal_ms)
    governance = GovernanceAgent().run(intent, context, causal)
    if governance["decision"] == "allow":
        governance = {**governance, "decision": "review",
                      "reasons": ["Remote evidence requires human review"]}
    record("governance", governance)
    decision = CoordinationAgent().run(governance)
    record("coordination", decision)
    record("audit", AuditAgent().run(messages))
    return {"decision": decision, "messages": messages}
