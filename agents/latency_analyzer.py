from __future__ import annotations

from typing import Optional

import yaml

from metrics.miner_profiler import get_profile
from .types import AgentPrediction


class LatencyAnalyzer:
  """Statistical agent focusing on latency trends and heartbeat degradation."""

  def __init__(self, thresholds_path: str = "config/thresholds.yaml") -> None:
    with open(thresholds_path, "r", encoding="utf-8") as f:
      cfg = yaml.safe_load(f) or {}
    self.latency_cfg = cfg.get("latency_ms", {})
    self.missed_cfg = cfg.get("missed_heartbeats", {})

  def predict(self, miner_id: str) -> Optional[AgentPrediction]:
    profile = get_profile(miner_id)
    if not profile:
      return None

    healthy = float(self.latency_cfg.get("healthy", 150))
    warning = float(self.latency_cfg.get("warning", 250))
    critical = float(self.latency_cfg.get("critical", 400))

    mh_warn = float(self.missed_cfg.get("warning_ratio", 0.05))
    mh_crit = float(self.missed_cfg.get("critical_ratio", 0.2))

    lat = profile.avg_latency_ms
    mh = profile.missed_heartbeat_ratio

    # Map latency to [0,1] risk score
    if lat <= healthy:
      latency_risk = 0.1
      severity = "healthy"
    elif lat <= warning:
      latency_risk = 0.4
      severity = "mild-latency"
    elif lat <= critical:
      latency_risk = 0.7
      severity = "warning-latency"
    else:
      latency_risk = 0.9
      severity = "critical-latency"

    # Missed heartbeat contribution
    if mh <= mh_warn:
      hb_risk = 0.1
    elif mh <= mh_crit:
      hb_risk = 0.5
      severity += "+heartbeat-warn"
    else:
      hb_risk = 0.9
      severity += "+heartbeat-critical"

    # Combine with simple average
    failure_probability = min(1.0, (latency_risk + hb_risk) / 2.0)

    rationale = (
      f"Latency analyzer: avg_latency={lat:.1f}ms, "
      f"missed_heartbeat_ratio={mh:.2f}, severity={severity}"
    )

    return AgentPrediction(
      miner_id=miner_id,
      agent_name="latency_analyzer",
      failure_probability=failure_probability,
      rationale=rationale,
    )

