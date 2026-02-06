from __future__ import annotations

import threading
import time
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional


@dataclass
class MinerMetrics:
  """Snapshot of a miner's health at a point in time."""

  miner_id: str
  timestamp: float
  latency_ms: float
  throughput_rps: float
  error_rate: float
  heartbeat_ok: bool

  def to_dict(self) -> Dict:
    return asdict(self)


_METRICS_LOCK = threading.Lock()
_LATEST_METRICS: Dict[str, MinerMetrics] = {}
_HISTORY: Dict[str, List[MinerMetrics]] = {}
_MAX_HISTORY = 300


def record_metrics(metrics: MinerMetrics) -> None:
  """Record latest metrics and append to history."""
  with _METRICS_LOCK:
    _LATEST_METRICS[metrics.miner_id] = metrics
    history = _HISTORY.setdefault(metrics.miner_id, [])
    history.append(metrics)
    if len(history) > _MAX_HISTORY:
      del history[0 : len(history) - _MAX_HISTORY]


def get_latest_metrics(miner_id: str) -> Optional[MinerMetrics]:
  with _METRICS_LOCK:
    return _LATEST_METRICS.get(miner_id)


def get_all_latest_metrics() -> List[MinerMetrics]:
  with _METRICS_LOCK:
    return list(_LATEST_METRICS.values())


def get_history(miner_id: str) -> List[MinerMetrics]:
  with _METRICS_LOCK:
    return list(_HISTORY.get(miner_id, []))


def list_miners() -> List[str]:
  with _METRICS_LOCK:
    return list(_LATEST_METRICS.keys())


def now_ts() -> float:
  return time.time()

