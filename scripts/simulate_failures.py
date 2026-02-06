from __future__ import annotations

import threading
import time
from typing import Iterable, List

import yaml

from agents.types import ArbitratedDecision
from dashboard.backend.state import STATE
from metrics.miner_profiler import update_profile


class FailureSimulation:
  """
  Drives the heartbeat monitor and oracle in a loop, and injects
  latency to miner-3 after a configured number of steps.
  """

  def __init__(self) -> None:
    with open("config/models.yaml", "r", encoding="utf-8") as f:
      cfg = yaml.safe_load(f) or {}
    sim = cfg.get("simulation", {})
    self.miner_ids: List[str] = sim.get("miner_ids", [])
    self.steps = int(sim.get("steps", 120))
    self.step_interval = float(sim.get("step_interval_seconds", 1))
    self.m3_after = int(sim.get("miner_3_latency_multiplier_after_step", 30))
    self.m3_mult = float(sim.get("miner_3_multiplier", 3.5))

    self._stop = threading.Event()
    self._thread: threading.Thread | None = None

  def start(self) -> None:
    if self._thread and self._thread.is_alive():
      return
    self._thread = threading.Thread(target=self._run_loop, daemon=True)
    self._thread.start()

  def stop(self) -> None:
    self._stop.set()
    if self._thread and self._thread.is_alive():
      self._thread.join(timeout=2.0)

  # Internal -----------------------------------------------------------------

  def _run_loop(self) -> None:
    step = 0
    while not self._stop.is_set() and step < self.steps:
      step += 1

      # Inject latency into miner-3 after N steps
      if step == self.m3_after:
        if "miner-3" in self.miner_ids:
          STATE.heartbeat.set_latency_multiplier("miner-3", self.m3_mult)

      metrics_batch = STATE.heartbeat.tick()
      for m in metrics_batch:
        update_profile(m)

      # Evaluate miners and update routing/oracle
      decisions: Iterable[ArbitratedDecision] = STATE.oracle_adapter.evaluate_miners(
        self.miner_ids
      )

      # Generate human-readable incident reports for reroute events
      for d in decisions:
        if d.recommended_action == "reroute":
          payload = STATE.publisher.last_decisions.get(d.miner_id)
          if payload:
            STATE.incident_generator.generate_incident(payload)

      time.sleep(self.step_interval)

