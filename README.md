Predictive Router Oracle
========================

An AI-driven routing oracle that continuously monitors Cortensor miners/validators, predicts failures before they occur, and proactively routes traffic to healthier nodes to avoid outages.

This project is built around four pillars:

- **Metrics collection** from miners/validators
- **Prediction agents** (statistical, ML-style, and reasoning) with an **Agent Arbitration Nexus**
- **Routing decision engine + Router Oracle** (off-chain router with optional on-chain registry)
- **Paid Prediction API, reports, and dashboard** for observability

The codebase is organized according to the required structure and comes with:

- A demo that simulates 5 miners and injects latency on Miner #3
- FastAPI-based prediction + routing APIs
- A simple dashboard that visualizes miner health, routing weights, and incidents
- Docker Compose for running the full demo stack

### Architecture Overview

- **metrics/**
  - `collector.py`: in-memory store of latest metrics and history per miner.
  - `heartbeat_monitor.py`: simulated latency/throughput/error/heartbeat signals for miners.
  - `miner_profiler.py`: rolling-window profiles (avg latency, error rate, missed heartbeats).
- **agents/**
  - `latency_analyzer.py`: statistical analyzer for latency + heartbeat degradation.
  - `failure_predictor.py`: simple ML-style classifier using logistic scoring on metrics.
  - `llm_reasoner.py`: rule-based LLM-style reasoning stub explaining likely causes.
  - `arbitration_nexus.py`: Agent Arbitration Nexus that:
    - aggregates agent predictions
    - filters outliers
    - computes a weighted failure probability
    - assigns confidence level and recommended action (`none`, `watch`, `reroute`).
- **router/**
  - `router_service.py`: in-memory router with a JSON-backed routing table and weighted miner selection.
  - `traffic_controller.py`: updates routing weights based on arbitrated decisions and thresholds.
- **oracle/**
  - `oracle_publisher.py`: logs and stores last decisions, appends reroute incidents to `reports/incidents.jsonl`.
  - `oracle_adapter.py`: orchestrates Nexus evaluation → routing updates → publishing.
  - `onchain_registry.sol`: optional on-chain registry for miner health/auditability (not required for the demo run).
- **api/**
  - `prediction_api.py`: FastAPI app:
    - `GET /predict/miner/{id}` (API-key protected)
    - `GET /predict/miners` (batch)
    - `GET /router/weights`, `POST /router/request`
    - `GET /dashboard/summary`, `GET /dashboard/incidents`
    - serves the dashboard SPA at `/`.
  - `auth.py`: simple API key auth using `PREDICTIVE_ROUTER_API_KEY` (default `demo-key`).
- **reports/**
  - `incident_generator.py`: renders pretty HTML incident reports from decisions.
  - `templates/incident.html.j2`: Jinja2 template for incident pages.
- **dashboard/**
  - `frontend/index.html`: minimal modern dashboard showing miner health, predictions, routing weights, and incidents in real time.
  - `backend/state.py`: creates shared singletons for metrics, agents, router, oracle, and incidents.
- **scripts/**
  - `simulate_failures.py`: simulation loop; drives metrics generation, injects latency into Miner #3, runs arbitration + routing updates, and generates incidents.
  - `demo_runner.py`: entry point that starts the simulation and launches the FastAPI server via Uvicorn.
- **config/**
  - `thresholds.yaml`: thresholds for latency, error rates, missed heartbeats, and routing behavior.
  - `models.yaml`: arbitration weights and simulation parameters (miner IDs, base latencies, etc.).

### How the Demo Works

1. **Five miners** (`miner-1` … `miner-5`) are simulated with base latencies defined in `config/models.yaml`.
2. `simulate_failures.FailureSimulation`:
   - ticks the `HeartbeatMonitor` every second to generate metrics
   - updates rolling profiles
   - passes metrics to the **Arbitration Nexus** via `OracleAdapter.evaluate_miners`.
3. The **Agent Arbitration Nexus** gets three views per miner:
   - `LatencyAnalyzer`
   - `FailurePredictor` (ML-style)
   - `LLMReasonerStub` (reasoning/explanation)
   and combines them into a single failure probability, confidence band, and action.
4. `traffic_controller.apply_decisions_to_routing` adjusts router weights:
   - `reroute` → decay weight of risky miner to near zero
   - `watch` → softly decay
   - `none` → slowly restore weight up to a max.
5. `OraclePublisher` stores last decisions and appends **incident JSON lines** when a reroute occurs; `IncidentGenerator` emits an HTML report per incident.
6. After a configurable number of steps, **Miner #3** gets a latency multiplier applied, triggering:
   - elevated latency and errors
   - higher predicted failure probability
   - Arbitration Nexus recommending **reroute**
   - router weights shifting traffic away from Miner #3.

### Running the Demo (Python, no Docker)

Prerequisites:
- Python 3.10+ recommended

```bash
cd predictive-router-oracle
python -m venv .venv
.venv\Scripts\activate  # on Windows
pip install -r requirements.txt
set PREDICTIVE_ROUTER_API_KEY=demo-key  # or your own
python scripts/demo_runner.py
```

Then open `http://localhost:8000` in your browser to see the dashboard.

The simulation will automatically:
- start with all miners roughly healthy and evenly weighted
- inject latency into `miner-3` after ~30 seconds (configurable)
- show `miner-3` failure probability and action escalating to `reroute`
- push `miner-3` routing weight close to 0 while other miners pick up the load
- log and render incident reports in the `reports/` directory.

You can also call the **paid prediction API** (requires API key header):

```bash
curl -H "x-api-key: demo-key" http://localhost:8000/predict/miner/miner-3
```

Example response:

```json
{
  "failure_probability": 0.82,
  "confidence": "high",
  "recommended_action": "reroute"
}
```

### Running via Docker Compose

```bash
cd predictive-router-oracle
docker compose up --build
```

This builds the image and runs `scripts/demo_runner.py` inside the container, exposing the FastAPI app and dashboard on `http://localhost:8000`.

### Extending / Productionizing

- **Real metrics**: replace `HeartbeatMonitor` with collectors that scrape real Cortensor miner RPC endpoints, logs, or telemetry.
- **LLM integration**: swap `LLMReasonerStub` with a real LLM call (OpenAI, Cortensor-native LLM, etc.) while keeping the same prediction interface.
- **On-chain routing registry**: wire `OracleAdapter` to also call `PredictiveRouterOnchainRegistry` so clients can verify miner eligibility and health on-chain.
- **Reverse proxy**: replace `/router/request` with an actual RPC / HTTP reverse proxy that forwards real inference or consensus traffic.

