from __future__ import annotations

from typing import Iterable, List

from agents.arbitration_nexus import AgentArbitrationNexus
from agents.types import ArbitratedDecision
from router.router_service import RouterService
from router.traffic_controller import apply_decisions_to_routing
from .oracle_publisher import OraclePublisher


class OracleAdapter:
  """
  Glue between:
  - Metrics + prediction agents
  - Arbitration Nexus
  - RouterService
  - Publisher / (optional) on-chain registry
  """

  def __init__(
    self,
    nexus: AgentArbitrationNexus,
    router: RouterService,
    publisher: OraclePublisher,
  ) -> None:
    self.nexus = nexus
    self.router = router
    self.publisher = publisher

  def evaluate_miners(self, miner_ids: Iterable[str]) -> List[ArbitratedDecision]:
    decisions: List[ArbitratedDecision] = []
    for miner_id in miner_ids:
      decision = self.nexus.evaluate_miner(miner_id)
      if decision:
        decisions.append(decision)

    if not decisions:
      return []

    apply_decisions_to_routing(self.router, decisions)
    self.publisher.publish(decisions)
    return decisions

