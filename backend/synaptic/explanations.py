"""Optional provider adapter for concise evidence summaries. Disabled by default."""
import json
import os
import time
from typing import Protocol
from urllib.error import URLError
from urllib.request import Request, urlopen
from pydantic import BaseModel, Field, ValidationError

class SummaryResponse(BaseModel):
    summary: str = Field(min_length=1, max_length=1000)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)

class SummaryProvider(Protocol):
    def summarize(self, evidence: dict) -> SummaryResponse: ...

class HttpSummaryProvider:
    """Adapter for a user-operated JSON summary endpoint."""
    def __init__(self, url, token=None, timeout=3, retries=1):
        self.url, self.token = url, token
        self.timeout, self.retries = timeout, min(2, max(0, retries))

    def summarize(self, evidence):
        data = json.dumps({"task":"decision_summary", "evidence":evidence}).encode()
        headers = {"Content-Type":"application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        for attempt in range(self.retries + 1):
            try:
                with urlopen(Request(self.url, data=data, headers=headers), timeout=self.timeout) as response:
                    payload = response.read(65537)
                    if len(payload) > 65536:
                        raise ValueError("Provider response too large")
                return SummaryResponse.model_validate_json(payload)
            except (OSError, URLError, ValueError, ValidationError):
                if attempt == self.retries:
                    raise
                time.sleep(0.1 * (attempt + 1))

def explain(result, provider=None):
    decision = result["decision"]
    fallback = " · ".join(decision["reasons"])
    if provider is None:
        url = os.environ.get("SYNAPTIC_SUMMARY_URL")
        if not url:
            return {"summary": fallback, "source":"policy", "usage":None}
        provider = HttpSummaryProvider(url, os.environ.get("SYNAPTIC_SUMMARY_TOKEN"))
    # Exclude original input and resource identifiers from provider requests.
    evidence = {"decision": decision["decision"], "reasons": decision["reasons"]}
    try:
        response = provider.summarize(evidence)
        return {"summary":response.summary, "source":"provider",
                "usage":{"input_tokens":response.input_tokens, "output_tokens":response.output_tokens}}
    except (OSError, URLError, ValueError, ValidationError):
        return {"summary":fallback, "source":"policy_fallback", "usage":None}
