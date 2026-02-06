from __future__ import annotations

from typing import Dict, Iterable

import yaml

from agents.types import ArbitratedDecision
from .router_service import RouterService


def apply_decisions_to_routing(
  router: RouterService,
  decisions: Iterable[ArbitratedDecision],
  thresholds_path: str = "config/thresholds.yaml",
) -> Dict[str, float]:
  """
  Update routing weights based on arbitrated decisions.

  - High failure probability -> aggressively reduce weight
  - Medium risk -> decay weight
  - Low risk -> slowly restore weight towards a baseline
  """
  with open(thresholds_path, "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f) or {}

  routing_cfg = cfg.get("routing", {})
  min_w = float(routing_cfg.get("min_weight", 0.01))
  max_w = float(routing_cfg.get("max_weight", 0.7))
  decay = float(routing_cfg.get("decay_factor", 0.5))
  recovery = float(routing_cfg.get("recovery_factor", 1.2))

  current = router.get_weights()
  updated: Dict[str, float] = dict(current)

  for d in decisions:
    existing = current.get(d.miner_id, max_w)

    if d.recommended_action == "reroute":
      new_w = max(min_w, existing * 0.1)
    elif d.recommended_action == "watch":
      new_w = max(min_w, existing * decay)
    else:  # "none" -> recover
      new_w = min(max_w, existing * recovery)

    updated[d.miner_id] = new_w

  # Renormalize so total weight ~ 1.0 for interpretability
  total = sum(updated.values()) or 1.0
  normalized = {m: w / total for m, w in updated.items()}
  router.set_weights(normalized)
  return normalized

