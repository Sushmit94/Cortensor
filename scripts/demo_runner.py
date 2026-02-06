from __future__ import annotations

import logging

import uvicorn

from api.prediction_api import app
from scripts.simulate_failures import FailureSimulation


logging.basicConfig(
  level=logging.INFO,
  format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)


def main() -> None:
  sim = FailureSimulation()
  sim.start()

  # Run FastAPI app with uvicorn
  uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

  sim.stop()


if __name__ == "__main__":
  main()

