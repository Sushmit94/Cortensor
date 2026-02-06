from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from statistics import mean
from typing import Deque, Dict, List

from .collector import MinerMetrics


@dataclass
class MinerProfile:
  miner_id: str
  avg_latency_ms: float
  avg_throughput_rps: float
  error_rate: float
  missed_heartbeat_ratio: float


_WINDOW_SIZE = 30
_WINDOWS: Dict[str, Deque[MinerMetrics]] = {}


def update_profile(sample: MinerMetrics) -> None:
  window = _WINDOWS.setdefault(sample.miner_id, deque(maxlen=_WINDOW_SIZE))
  window.append(sample)


def get_profile(miner_id: str) -> MinerProfile | None:
  window = _WINDOWS.get(miner_id)
  if not window:
    return None

  latencies = [m.latency_ms for m in window]
  throughputs = [m.throughput_rps for m in window]
  error_rates = [m.error_rate for m in window]
  missed = [0 if m.heartbeat_ok else 1 for m in window]

  return MinerProfile(
    miner_id=miner_id,
    avg_latency_ms=mean(latencies),
    avg_throughput_rps=mean(throughputs),
    error_rate=mean(error_rates),
    missed_heartbeat_ratio=sum(missed) / len(missed),
  )


def get_all_profiles() -> List[MinerProfile]:
  return [p for p in (get_profile(mid) for mid in _WINDOWS.keys()) if p is not None]

