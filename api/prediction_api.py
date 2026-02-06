from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from agents.types import ArbitratedDecision
from api.auth import require_api_key
from dashboard.backend.state import STATE
from metrics.collector import get_latest_metrics
from metrics.miner_profiler import get_profile


app = FastAPI(title="Predictive Router Oracle")


# Static dashboard frontend ---------------------------------------------------

frontend_dir = Path("dashboard/frontend")
if frontend_dir.exists():
  app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


@app.get("/", response_class=HTMLResponse)
async def root() -> HTMLResponse:
  """Serve the dashboard SPA."""
  index_path = frontend_dir / "index.html"
  if index_path.exists():
    return FileResponse(str(index_path))
  return HTMLResponse("<h1>Predictive Router Oracle</h1>", status_code=200)


# Core prediction API --------------------------------------------------------

def _decision_to_response(d: ArbitratedDecision) -> Dict:
  return {
    "miner_id": d.miner_id,
    "failure_probability": d.failure_probability,
    "confidence": d.confidence,
    "recommended_action": d.recommended_action,
  }


@app.get("/predict/miner/{miner_id}")
async def predict_miner(miner_id: str, _: str = Depends(require_api_key)) -> Dict:
  """Paid endpoint returning failure probability and recommended action."""
  decision = STATE.nexus.evaluate_miner(miner_id)
  if not decision:
    raise HTTPException(status_code=404, detail="No metrics for miner")
  return _decision_to_response(decision)


@app.get("/predict/miners")
async def predict_miners(_: str = Depends(require_api_key)) -> List[Dict]:
  """Batch prediction for all known miners."""
  out: List[Dict] = []
  for miner_id in STATE.get_miner_ids():
    d = STATE.nexus.evaluate_miner(miner_id)
    if d:
      out.append(_decision_to_response(d))
  return out


# Router endpoints -----------------------------------------------------------

@app.get("/router/weights")
async def get_router_weights() -> Dict[str, float]:
  return STATE.router.get_weights()


@app.post("/router/request")
async def route_request() -> Dict[str, Optional[str]]:
  """
  Demo-only endpoint that returns which miner would receive a request.

  In a production system this would reverse proxy / RPC-gateway to the chosen miner.
  """
  miner = STATE.router.choose_miner()
  return {"routed_to": miner}


# Dashboard data endpoints ---------------------------------------------------

@app.get("/dashboard/summary")
async def dashboard_summary() -> Dict:
  miners_summary: List[Dict] = []
  weights = STATE.router.get_weights()
  last_decisions = STATE.publisher.last_decisions

  for miner_id in STATE.get_miner_ids():
    latest = get_latest_metrics(miner_id)
    profile = get_profile(miner_id)
    decision = last_decisions.get(miner_id)

    miners_summary.append(
      {
        "miner_id": miner_id,
        "latency_ms": profile.avg_latency_ms if profile else (latest.latency_ms if latest else None),
        "error_rate": profile.error_rate if profile else (latest.error_rate if latest else 0.0),
        "missed_heartbeat_ratio": profile.missed_heartbeat_ratio if profile else 0.0,
        "failure_probability": decision.get("failure_probability", 0.0) if decision else 0.0,
        "confidence": decision.get("confidence", "low") if decision else "low",
        "recommended_action": decision.get("recommended_action", "none") if decision else "none",
        "weight": weights.get(miner_id, 0.0),
      }
    )

  return {"miners": miners_summary}


@app.get("/dashboard/incidents")
async def dashboard_incidents(limit: int = 20) -> List[Dict]:
  path = os.path.join("reports", "incidents.jsonl")
  if not os.path.exists(path):
    return []

  with open(path, "r", encoding="utf-8") as f:
    lines = [ln.strip() for ln in f.readlines() if ln.strip()]
  events = [json.loads(ln) for ln in lines[-limit:]]
  return events

