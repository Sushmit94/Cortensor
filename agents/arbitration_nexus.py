from __future__ import annotations

import logging
from statistics import mean, pstdev
from typing import Dict, Iterable, List, Optional

import yaml

from .failure_predictor import FailurePredictor
from .latency_analyzer import LatencyAnalyzer
from .llm_reasoner import LLMReasonerStub
from .types import (
  AgentPrediction,
  ArbitratedDecision,
  Confidence,
  RecommendedAction,
)

log = logging.getLogger(__name__)


class AgentArbitrationNexus:
  """
  Meta-agent that arbitrates between multiple prediction agents.
  """

  def __init__(
    self,
    thresholds_path: str = "config/thresholds.yaml",
    models_path: str = "config/models.yaml",
  ) -> None:
    with open(thresholds_path, "r", encoding="utf-8") as f:
      self.thresholds = yaml.safe_load(f) or {}
    with open(models_path, "r", encoding="utf-8") as f:
      self.models_cfg = yaml.safe_load(f) or {}

    self.latency_analyzer = LatencyAnalyzer(thresholds_path)
    self.failure_predictor = FailurePredictor(thresholds_path)
    self.llm_reasoner = LLMReasonerStub()

    agents_cfg = self.models_cfg.get("agents", {})
    self.agent_weights: Dict[str, float] = {
      "latency_analyzer": float(agents_cfg.get("latency_analyzer", {}).get("weight", 0.3))
      if isinstance(agents_cfg.get("latency_analyzer"), dict)
      else float(agents_cfg.get("latency_analyzer", 0.3)),
      "failure_predictor": float(agents_cfg.get("failure_predictor", {}).get("weight", 0.5))
      if isinstance(agents_cfg.get("failure_predictor"), dict)
      else float(agents_cfg.get("failure_predictor", 0.5)),
      "llm_reasoner": float(agents_cfg.get("llm_reasoner", {}).get("weight", 0.2))
      if isinstance(agents_cfg.get("llm_reasoner"), dict)
      else float(agents_cfg.get("llm_reasoner", 0.2)),
    }

    arb_cfg = self.models_cfg.get("arbitration", {})
    self.outlier_stddev_threshold = float(arb_cfg.get("outlier_stddev_threshold", 1.0))
    self.high_conf_spread = float(arb_cfg.get("high_confidence_spread", 0.1))
    self.medium_conf_spread = float(arb_cfg.get("medium_confidence_spread", 0.25))

    self.reroute_threshold = float(
      self.thresholds.get("failure_probability", {}).get("reroute", 0.7)
    )
    self.watch_threshold = float(
      self.thresholds.get("failure_probability", {}).get("watch", 0.4)
    )

  # Public API ---------------------------------------------------------------

  def evaluate_miner(self, miner_id: str) -> Optional[ArbitratedDecision]:
    preds = self._collect_predictions(miner_id)
    if not preds:
      return None

    filtered = self._filter_outliers(preds)
    score = self._weighted_score(filtered)
    confidence = self._estimate_confidence(filtered)
    action = self._select_action(score)

    log.info(
      "Arbitrated decision for %s: prob=%.2f, confidence=%s, action=%s",
      miner_id,
      score,
      confidence,
      action,
    )

    return ArbitratedDecision(
      miner_id=miner_id,
      failure_probability=score,
      confidence=confidence,
      recommended_action=action,
      agent_predictions={p.agent_name: p for p in filtered},
    )

  # Internals ----------------------------------------------------------------

  def _collect_predictions(self, miner_id: str) -> List[AgentPrediction]:
    agents = [
      self.latency_analyzer,
      self.failure_predictor,
      self.llm_reasoner,
    ]
    results: List[AgentPrediction] = []
    for agent in agents:
      try:
        pred = agent.predict(miner_id)
        if pred is not None:
          results.append(pred)
      except Exception as exc:  # pragma: no cover - defensive logging
        log.exception("Agent %s failed for miner %s: %s", agent, miner_id, exc)
    return results

  def _filter_outliers(self, preds: Iterable[AgentPrediction]) -> List[AgentPrediction]:
    preds = list(preds)
    if len(preds) <= 2:
      return preds

    probs = [p.failure_probability for p in preds]
    mu = mean(probs)
    sigma = pstdev(probs) if len(probs) > 1 else 0.0

    if sigma == 0.0:
      return preds

    threshold = self.outlier_stddev_threshold
    filtered = [
      p for p in preds if abs(p.failure_probability - mu) / sigma <= threshold
    ]

    if not filtered:
      return preds
    return filtered

  def _weighted_score(self, preds: Iterable[AgentPrediction]) -> float:
    num = 0.0
    den = 0.0
    for p in preds:
      w = float(self.agent_weights.get(p.agent_name, 0.0))
      if w <= 0:
        continue
      num += w * p.failure_probability
      den += w
    if den == 0.0:
      return 0.0
    return max(0.0, min(1.0, num / den))

  def _estimate_confidence(self, preds: Iterable[AgentPrediction]) -> Confidence:
    preds = list(preds)
    if not preds:
      return "low"
    if len(preds) == 1:
      return "medium"

    probs = [p.failure_probability for p in preds]
    spread = max(probs) - min(probs)

    if spread <= self.high_conf_spread:
      return "high"
    if spread <= self.medium_conf_spread:
      return "medium"
    return "low"

  def _select_action(self, failure_probability: float) -> RecommendedAction:
    if failure_probability >= self.reroute_threshold:
      return "reroute"
    if failure_probability >= self.watch_threshold:
      return "watch"
    return "none"

