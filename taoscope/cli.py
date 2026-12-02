"""CLI entrypoint for TaoScope (`python -m taoscope ...`)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import uvicorn

from .evaluators import simulate_amm_harvest_strategy, simulate_yuma_consensus_v2
from .forensics import DEFAULT_WATCHLIST_NETUIDS, enrich_subnet_forensics
from .subtensor_rpc import fetch_live_subnets


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="taoscope",
        description="TaoScope — Live Bittensor dTAO Intelligence, Forensic Risk Scanner & Evaluation CLI",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="Query live Bittensor Finney/Testnet Subtensor RPC & score subnets")
    p_scan.add_argument("--network", choices=["finney", "testnet"], default="finney")
    p_scan.add_argument("--tao-usd", type=float, default=180.68)
    p_scan.add_argument("--serverless-only", action="store_true")
    p_scan.add_argument("--save-snapshot", type=str, default="")
    p_scan.add_argument("--json", action="store_true")

    p_slip = sub.add_parser("slippage", help="Simulate Dynamic TAO AMM lump-sum vs chunked harvesting")
    p_slip.add_argument("--tao-reserve", type=float, required=True)
    p_slip.add_argument("--alpha-reserve", type=float, required=True)
    p_slip.add_argument("--sell-alpha", type=float, required=True)
    p_slip.add_argument("--chunks", type=int, default=7)
    p_slip.add_argument("--refill-pct", type=float, default=35.0)

    p_yuma = sub.add_parser("yuma-sim", help="Run Yuma Consensus v2 + Liquid-Alpha collusion clipping demo")
    p_yuma.add_argument("--kappa", type=float, default=0.5)
    p_yuma.add_argument("--liquid-alpha", type=float, default=0.7)

    p_serve = sub.add_parser("serve", help="Launch TaoScope Studio Web UI & FastAPI server")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8420)

    args = parser.parse_args(argv)

    if args.cmd == "scan":
        raw = fetch_live_subnets(DEFAULT_WATCHLIST_NETUIDS, network=args.network, tao_usd_price=args.tao_usd)
        if args.save_snapshot:
            out_path = Path(args.save_snapshot)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
        enriched = [enrich_subnet_forensics(s) for s in raw["subnets"]]
        if args.serverless_only:
            enriched = [s for s in enriched if s["profile"]["deployment_mode"] == "serverless-upload"]
        enriched.sort(key=lambda x: x["opportunity_score"], reverse=True)
        if args.json:
            print(json.dumps({**raw, "subnets": enriched}, indent=2))
        else:
            print(
                f"TaoScope Live Scan | {raw['chain_name']} ({raw['network']}) | "
                f"Block #{raw['block_height']:,} | Total Subnets: {raw['total_networks']}"
            )
            print(f"{'SN':>4}  {'Name':<22} {'Mode':<17} {'Burn(t)':>8} {'Pool$/d':>9} {'Alpha$':>7} {'Score':>5}  Verdict / Flags")
            print("-" * 104)
            for s in enriched:
                flags = ", ".join(f["code"] for f in s["risk_flags"]) or "CLEAN"
                print(
                    f"SN{s['netuid']:<3} {s['profile']['name'][:21]:<22} {s['profile']['deployment_mode']:<17} "
                    f"{s['burn_tao']:>8.4f} {s['daily_miner_pool_usd']:>9,.0f} {s['alpha_price_usd']:>7.2f} "
                    f"{s['opportunity_score']:>5.1f}  {s['verdict']} ({flags})"
                )
        return 0

    if args.cmd == "slippage":
        res = simulate_amm_harvest_strategy(
            tao_reserve=args.tao_reserve,
            alpha_reserve=args.alpha_reserve,
            total_sell_alpha=args.sell_alpha,
            chunks=args.chunks,
            external_refill_pct_per_chunk=args.refill_pct,
        )
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "yuma-sim":
        res = simulate_yuma_consensus_v2(
            validator_stakes=[0.40, 0.35, 0.25],
            weight_matrix=[
                [0.50, 0.30, 0.20, 0.00],
                [0.45, 0.35, 0.15, 0.05],
                [0.10, 0.10, 0.10, 0.70],
            ],
            kappa=args.kappa,
            liquid_alpha=args.liquid_alpha,
        )
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "serve":
        uvicorn.run("taoscope.api:app", host=args.host, port=args.port, reload=False)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
