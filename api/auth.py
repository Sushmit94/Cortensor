from __future__ import annotations

import os

from fastapi import Depends, Header, HTTPException, status


def get_api_key(x_api_key: str | None = Header(default=None)) -> str:
  expected = os.getenv("PREDICTIVE_ROUTER_API_KEY", "demo-key")
  if not x_api_key or x_api_key != expected:
    raise HTTPException(
      status_code=status.HTTP_401_UNAUTHORIZED,
      detail="Invalid or missing API key",
    )
  return x_api_key


def require_api_key(api_key: str = Depends(get_api_key)) -> str:  # pragma: no cover - trivial
  return api_key

