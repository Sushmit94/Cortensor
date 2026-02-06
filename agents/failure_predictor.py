from __future__ import annotations

from math import exp
from typing import Optional

import yaml

from metrics.collector import get_latest_metrics
from metrics.miner_profiler import get_profile
from .types import AgentPrediction


class FailurePredictor:
  """Simple ML-style classifier using logistic-style scoring."""

  def __init__(self, thresholds_path: str = "config/thresholds.yaml") -> None:
    with open(thresholds_path, "r", encoding="utf-8") as f:
      cfg = yaml.safe_load(f) or {}
    self.latency_cfg = cfg.get("latency_ms", {})
    self.err_cfg = cfg.get("error_rate", {})
    self.missed_cfg = cfg.get("missed_heartbeats", {})

  def _logistic(self, x: float) -> float:
    return 1.0 / (1.0 + exp(-x))

  def predict(self, miner_id: str) -> Optional[AgentPrediction]:
    latest = get_latest_metrics(miner_id)
    profile = get_profile(miner_id)
    if not latest or not profile:
      return None

    healthy_lat = float(self.latency_cfg.get("healthy", 150))
    warn_err = float(self.err_cfg.get("warning", 0.05))
    crit_err = float(self.err_cfg.get("critical", 0.15))
    mh_crit = float(self.missed_cfg.get("critical_ratio", 0.2))

    # Features
    lat_ratio = profile.avg_latency_ms / healthy_lat
    err_ratio = latest.error_rate / crit_err if crit_err > 0 else 0.0
    miss_ratio = profile.missed_heartbeat_ratio / mh_crit if mh_crit > 0 else 0.0

    # Weighted linear score -> logistic
    z = 0.8 * (lat_ratio - 1.0) + 1.2 * err_ratio + 1.5 * miss_ratio
    failure_probability = float(max(0.0, min(1.0, self._logistic(z))))

    rationale = (
      "Failure predictor: "
      f"lat_ratio={lat_ratio:.2f}, err_ratio={err_ratio:.2f}, "
      f"miss_ratio={miss_ratio:.2f}"
    )

    return AgentPrediction(
      miner_id=miner_id,
      agent_name="failure_predictor",
      failure_probability=failure_probability,
      rationale=rationale,
    )

