from __future__ import annotations

import json
import os
import random
import threading
import time
from typing import Dict, Optional


class RouterService:
  """
  Simple in-memory router backed by a JSON routing table.

  Acts as a reverse-proxy-like component that chooses which miner to send
  traffic to based on routing weights updated by the oracle.
  """

  def __init__(self, table_path: str = "router/routing_table.json") -> None:
    self.table_path = table_path
    self._lock = threading.Lock()
    self._table: Dict = {"miners": {}, "last_updated": None}
    self._load()

  # Persistence --------------------------------------------------------------

  def _load(self) -> None:
    if not os.path.exists(self.table_path):
      return
    with open(self.table_path, "r", encoding="utf-8") as f:
      data = json.load(f)
    with self._lock:
      self._table = data

  def _save(self) -> None:
    os.makedirs(os.path.dirname(self.table_path), exist_ok=True)
    with open(self.table_path, "w", encoding="utf-8") as f:
      json.dump(self._table, f, indent=2)

  # Public API ---------------------------------------------------------------

  def get_routing_table(self) -> Dict:
    with self._lock:
      return dict(self._table)

  def set_weights(self, weights: Dict[str, float]) -> None:
    with self._lock:
      miners = self._table.setdefault("miners", {})
      for miner_id, weight in weights.items():
        miners.setdefault(miner_id, {})
        miners[miner_id]["weight"] = float(max(0.0, weight))
      self._table["last_updated"] = time.time()
      self._save()

  def get_weights(self) -> Dict[str, float]:
    with self._lock:
      miners = self._table.get("miners", {})
      return {mid: float(info.get("weight", 0.0)) for mid, info in miners.items()}

  def choose_miner(self) -> Optional[str]:
    """Weighted random selection of a miner for routing a request."""
    weights = self.get_weights()
    if not weights:
      return None

    items = [(m, w) for m, w in weights.items() if w > 0.0]
    if not items:
      return None

    miners, wts = zip(*items)
    total = sum(wts)
    if total <= 0:
      return None

    r = random.random() * total
    upto = 0.0
    for miner, w in zip(miners, wts):
      upto += w
      if upto >= r:
        return miner
    return miners[-1]

