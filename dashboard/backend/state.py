from __future__ import annotations

import threading
from typing import Dict, List

import yaml

from agents.arbitration_nexus import AgentArbitrationNexus
from metrics.heartbeat_monitor import HeartbeatMonitor
from oracle.oracle_adapter import OracleAdapter
from oracle.oracle_publisher import OraclePublisher
from reports.incident_generator import IncidentGenerator
from router.router_service import RouterService


class SystemState:
  """Holds shared singletons for the demo stack."""

  def __init__(self) -> None:
    with open("config/models.yaml", "r", encoding="utf-8") as f:
      cfg = yaml.safe_load(f) or {}

    sim_cfg = cfg.get("simulation", {})
    miner_ids: List[str] = sim_cfg.get("miner_ids", [])
    base_latencies: Dict[str, float] = sim_cfg.get("base_latencies_ms", {})

    self.miner_ids: List[str] = miner_ids
    self.heartbeat = HeartbeatMonitor(base_latencies)
    self.router = RouterService()
    self.nexus = AgentArbitrationNexus()
    self.publisher = OraclePublisher()
    self.incident_generator = IncidentGenerator()
    self.oracle_adapter = OracleAdapter(self.nexus, self.router, self.publisher)

    self._lock = threading.Lock()

  def get_miner_ids(self) -> List[str]:
    return list(self.miner_ids)


STATE = SystemState()

