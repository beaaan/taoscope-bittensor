"""FastAPI backend for TaoScope Studio — Live Finney/Testnet Explorer & Deterministic Eval Suite."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .evaluators import (
    evaluate_miner_archetype,
    simulate_amm_harvest_strategy,
    simulate_yuma_consensus_v2,
)
from .forensics import DEFAULT_WATCHLIST_NETUIDS, enrich_subnet_forensics
from .subtensor_rpc import fetch_live_subnets

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_SNAPSHOT = ROOT_DIR / "data" / "finney_snapshot.json"
WEB_INDEX = ROOT_DIR / "web" / "index.html"


def _load_snapshot() -> dict[str, Any] | None:
    if DATA_SNAPSHOT.exists():
        return json.loads(DATA_SNAPSHOT.read_text(encoding="utf-8"))
    return None


def get_enriched_subnets(
    network: str = "finney",
    live: bool = True,
    tao_usd: float = 180.68,
    serverless_only: bool = False,
    max_burn_tao: float | None = None,
    no_hidden_collateral: bool = False,
) -> dict[str, Any]:
    raw_data: dict[str, Any] | None = None
    source = "live_rpc"

    if live:
        try:
            raw_data = fetch_live_subnets(
                DEFAULT_WATCHLIST_NETUIDS,
                network=network,
                tao_usd_price=tao_usd,
                timeout=15,
            )
        except Exception as exc:
            snap = _load_snapshot()
            if snap is None:
                raise HTTPException(status_code=502, detail=f"Live RPC failed and no snapshot available: {exc}")
            raw_data = snap
            source = "snapshot_fallback"
    else:
        raw_data = _load_snapshot()
        source = "snapshot"
        if raw_data is None:
            raw_data = fetch_live_subnets(
                DEFAULT_WATCHLIST_NETUIDS,
                network=network,
                tao_usd_price=tao_usd,
                timeout=15,
            )
            source = "live_rpc"

    enriched = [enrich_subnet_forensics(s) for s in raw_data["subnets"]]

    if serverless_only:
        enriched = [s for s in enriched if s["profile"]["deployment_mode"] == "serverless-upload"]
    if max_burn_tao is not None:
        enriched = [s for s in enriched if s["burn_tao"] <= max_burn_tao]
    if no_hidden_collateral:
        enriched = [s for s in enriched if s["profile"]["hidden_collateral_usd"] == 0]

    enriched.sort(key=lambda x: x["opportunity_score"], reverse=True)

    return {
        "network": raw_data["network"],
        "chain_name": raw_data["chain_name"],
        "block_height": raw_data["block_height"],
        "total_networks": raw_data["total_networks"],
        "tao_usd_price": raw_data["tao_usd_price"],
        "queried_at": raw_data["queried_at"],
        "source": source,
        "count": len(enriched),
        "subnets": enriched,
    }


class AmmSimRequest(BaseModel):
    tao_reserve: float = Field(gt=0, default=3035.62)
    alpha_reserve: float = Field(gt=0, default=1302860.11)
    total_sell_alpha: float = Field(gt=0, default=25000.0)
    chunks: int = Field(ge=1, le=30, default=7)
    external_refill_pct_per_chunk: float = Field(ge=0.0, le=100.0, default=35.0)


class YumaSimRequest(BaseModel):
    validator_stakes: list[float] = Field(default=[0.40, 0.35, 0.25])
    weight_matrix: list[list[float]] = Field(
        default=[
            [0.50, 0.30, 0.20, 0.00],
            [0.45, 0.35, 0.15, 0.05],
            [0.10, 0.10, 0.10, 0.70],  # outlier validator attempting self-voting collusion
        ]
    )
    kappa: float = Field(gt=0.0, le=1.0, default=0.5)
    liquid_alpha: float = Field(gt=0.0, le=1.0, default=0.7)
    epochs: int = Field(ge=1, le=100, default=12)


class EvalSimRequest(BaseModel):
    archetype: str = Field(default="soup_pool")
    candidates: list[dict[str, Any]] = Field(
        default=[
            {"name": "miner-soup-alpha", "accuracy": 0.79, "diversity": 0.85, "kl_divergence": 0.0512, "bits_per_param": 2.0, "latency_s": 1.8, "cost_usd": 0.004},
            {"name": "miner-soup-beta", "accuracy": 0.76, "diversity": 0.92, "kl_divergence": 0.0521, "bits_per_param": 2.0, "latency_s": 2.6, "cost_usd": 0.006},
            {"name": "miner-soup-gamma", "accuracy": 0.72, "diversity": 0.40, "kl_divergence": 0.0680, "bits_per_param": 2.0, "latency_s": 4.2, "cost_usd": 0.015},
            {"name": "miner-overfit", "accuracy": 0.63, "diversity": 0.20, "kl_divergence": 0.0490, "bits_per_param": 2.35, "latency_s": 9.0, "cost_usd": 0.040},
        ]
    )


def create_app() -> FastAPI:
    app = FastAPI(
        title="TaoScope — Bittensor Dynamic TAO Intelligence & Evaluation Studio",
        version="1.0.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    def serve_index() -> FileResponse:
        return FileResponse(WEB_INDEX)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "service": "TaoScope",
            "version": "1.0.0",
            "status": "ok",
            "capabilities": [
                "live-finney-subtensor-rpc",
                "dtao-amm-slippage-simulator",
                "yuma-consensus-v2-simulator",
                "forensic-trap-scanner",
                "multi-subnet-eval-harness",
            ],
        }

    @app.get("/api/subnets")
    def list_subnets(
        network: str = Query(default="finney", pattern="^(finney|testnet)$"),
        live: bool = Query(default=False),
        tao_usd: float = Query(default=180.68, gt=0),
        serverless_only: bool = Query(default=False),
        max_burn_tao: float | None = Query(default=None, ge=0),
        no_hidden_collateral: bool = Query(default=False),
    ) -> dict[str, Any]:
        return get_enriched_subnets(
            network=network,
            live=live,
            tao_usd=tao_usd,
            serverless_only=serverless_only,
            max_burn_tao=max_burn_tao,
            no_hidden_collateral=no_hidden_collateral,
        )

    @app.post("/api/simulate/amm")
    def sim_amm(req: AmmSimRequest) -> dict[str, Any]:
        return simulate_amm_harvest_strategy(
            tao_reserve=req.tao_reserve,
            alpha_reserve=req.alpha_reserve,
            total_sell_alpha=req.total_sell_alpha,
            chunks=req.chunks,
            external_refill_pct_per_chunk=req.external_refill_pct_per_chunk,
        )

    @app.post("/api/simulate/yuma")
    def sim_yuma(req: YumaSimRequest) -> dict[str, Any]:
        try:
            return simulate_yuma_consensus_v2(
                validator_stakes=req.validator_stakes,
                weight_matrix=req.weight_matrix,
                kappa=req.kappa,
                liquid_alpha=req.liquid_alpha,
                epochs=req.epochs,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/api/simulate/eval")
    def sim_eval(req: EvalSimRequest) -> dict[str, Any]:
        try:
            return evaluate_miner_archetype(req.archetype, req.candidates)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    return app


app = create_app()
