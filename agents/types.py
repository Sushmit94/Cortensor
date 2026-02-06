from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Literal


Confidence = Literal["low", "medium", "high"]
RecommendedAction = Literal["none", "watch", "reroute"]


@dataclass
class AgentPrediction:
  miner_id: str
  agent_name: str
  failure_probability: float  # 0.0 - 1.0
  rationale: str


@dataclass
class ArbitratedDecision:
  miner_id: str
  failure_probability: float
  confidence: Confidence
  recommended_action: RecommendedAction
  agent_predictions: Dict[str, AgentPrediction]

