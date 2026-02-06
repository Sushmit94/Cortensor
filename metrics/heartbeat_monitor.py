from __future__ import annotations

import random
from typing import Dict

from .collector import MinerMetrics, now_ts, record_metrics


class HeartbeatMonitor:
  """Simulated heartbeat + basic metrics generator for miners."""

  def __init__(self, base_latencies_ms: Dict[str, float]) -> None:
    self.base_latencies_ms = base_latencies_ms
    self.latency_multipliers: Dict[str, float] = {m: 1.0 for m in base_latencies_ms}

  def set_latency_multiplier(self, miner_id: str, multiplier: float) -> None:
    self.latency_multipliers[miner_id] = multiplier

  def tick(self):
    """Generate one sample for each miner and return the metrics."""
    results = []
    for miner_id, base_latency in self.base_latencies_ms.items():
      multiplier = self.latency_multipliers.get(miner_id, 1.0)
      latency = random.gauss(base_latency * multiplier, 10.0)
      latency = max(5.0, latency)

      # Higher latency increases error probability and missed heartbeats
      latency_factor = min(latency / (base_latency * 2.0), 3.0)
      error_rate = min(random.random() * 0.03 * latency_factor, 0.5)
      heartbeat_ok = random.random() > 0.01 * latency_factor

      throughput = max(5.0, random.gauss(50.0 / latency_factor, 5.0))

      metrics = MinerMetrics(
        miner_id=miner_id,
        timestamp=now_ts(),
        latency_ms=latency,
        throughput_rps=throughput,
        error_rate=error_rate,
        heartbeat_ok=heartbeat_ok,
      )
      record_metrics(metrics)
      results.append(metrics)

    return results


