from __future__ import annotations

from typing import Optional

from metrics.miner_profiler import get_profile
from .types import AgentPrediction


class LLMReasonerStub:
  """
  Lightweight rule-based "LLM" reasoner.

  This is intentionally simple and self-contained so a real LLM call
  can be plugged in later without changing the public interface.
  """

  def predict(self, miner_id: str) -> Optional[AgentPrediction]:
    profile = get_profile(miner_id)
    if not profile:
      return None

    lat = profile.avg_latency_ms
    err = profile.error_rate
    missed = profile.missed_heartbeat_ratio

    # Heuristic narrative reasoning-style rules
    if lat > 350 and (err > 0.12 or missed > 0.2):
      prob = 0.9
      verdict = "high"
      cause = (
        "sustained high latency with elevated errors/heartbeats, "
        "likely resource saturation or network partition imminent"
      )
    elif lat > 250 or err > 0.08 or missed > 0.1:
      prob = 0.65
      verdict = "medium"
      cause = (
        "degradation in one or more signals; miner is unstable and may fail "
        "without mitigation"
      )
    else:
      prob = 0.25
      verdict = "low"
      cause = "signals within normal bounds; only mild fluctuations expected"

    rationale = (
      "LLM-style reasoning: "
      f"latency={lat:.1f}ms, error_rate={err:.2f}, missed_heartbeat_ratio={missed:.2f}; "
      f"qualitative verdict={verdict}, cause={cause}"
    )

    return AgentPrediction(
      miner_id=miner_id,
      agent_name="llm_reasoner",
      failure_probability=prob,
      rationale=rationale,
    )

