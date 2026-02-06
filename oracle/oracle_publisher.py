from __future__ import annotations

import json
import logging
import os
import time
from typing import Dict, Iterable, List

from agents.types import ArbitratedDecision

log = logging.getLogger(__name__)


class OraclePublisher:
  """
  Publishes routing and prediction decisions for auditability.

  For the demo we:
  - Log decisions to stdout
  - Append JSON lines to reports/incidents.jsonl when reroutes occur
  """

  def __init__(self, reports_dir: str = "reports") -> None:
    self.reports_dir = reports_dir
    os.makedirs(self.reports_dir, exist_ok=True)
    self._incidents_path = os.path.join(self.reports_dir, "incidents.jsonl")
    self._last_decisions: Dict[str, Dict] = {}

  @property
  def last_decisions(self) -> Dict[str, Dict]:
    return dict(self._last_decisions)

  def publish(self, decisions: Iterable[ArbitratedDecision]) -> None:
    serialized: List[Dict] = []
    for d in decisions:
      payload = {
        "miner_id": d.miner_id,
        "failure_probability": d.failure_probability,
        "confidence": d.confidence,
        "recommended_action": d.recommended_action,
        "agent_predictions": {
          name: {
            "failure_probability": p.failure_probability,
            "rationale": p.rationale,
          }
          for name, p in d.agent_predictions.items()
        },
        "timestamp": time.time(),
      }
      self._last_decisions[d.miner_id] = payload
      serialized.append(payload)
      log.info("Oracle decision: %s", json.dumps(payload, ensure_ascii=False))

      if d.recommended_action == "reroute":
        self._append_incident(payload)

  def _append_incident(self, payload: Dict) -> None:
    line = json.dumps(payload, ensure_ascii=False)
    with open(self._incidents_path, "a", encoding="utf-8") as f:
      f.write(line + "\n")

