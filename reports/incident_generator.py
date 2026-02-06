from __future__ import annotations

import os
import time
from typing import Dict

from jinja2 import Environment, FileSystemLoader, select_autoescape


class IncidentGenerator:
  """
  Generates human-readable incident reports from oracle decisions.

  For the demo we:
  - Render a small HTML report per reroute event into reports/ directory
  """

  def __init__(self, templates_dir: str = "reports/templates", out_dir: str = "reports"):
    self.templates_dir = templates_dir
    self.out_dir = out_dir
    os.makedirs(self.out_dir, exist_ok=True)

    self.env = Environment(
      loader=FileSystemLoader(self.templates_dir),
      autoescape=select_autoescape(["html", "xml"]),
    )

  def generate_incident(self, decision_payload: Dict) -> str:
    miner_id = decision_payload.get("miner_id", "unknown")
    ts = decision_payload.get("timestamp", time.time())
    filename = f"incident_{miner_id}_{int(ts)}.html"
    out_path = os.path.join(self.out_dir, filename)

    template = self.env.get_template("incident.html.j2")
    html = template.render(incident=decision_payload)

    with open(out_path, "w", encoding="utf-8") as f:
      f.write(html)

    return out_path

