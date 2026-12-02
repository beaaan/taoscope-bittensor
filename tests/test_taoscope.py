"""Comprehensive deterministic & live-RPC test suite for TaoScope."""
from __future__ import annotations

import json
import threading
import time
import unittest
import urllib.request

import uvicorn

from taoscope.api import create_app
from taoscope.evaluators import (
    compute_gini,
    evaluate_miner_archetype,
    simulate_amm_harvest_strategy,
    simulate_yuma_consensus_v2,
)
from taoscope.forensics import enrich_subnet_forensics
from taoscope.subtensor_rpc import (
    compute_dtao_sell_slippage,
    decode_le_uint,
    fetch_live_subnets,
    storage_key_netuid,
    storage_key_plain,
)


class TestTaoScopeCore(unittest.TestCase):
    def test_substrate_storage_keys_and_le_decoding(self) -> None:
        k_plain = storage_key_plain("SubtensorModule", "TotalNetworks")
        self.assertTrue(k_plain.startswith("0x"))
        self.assertEqual(len(k_plain), 2 + 64)

        k_sn127 = storage_key_netuid("SubtensorModule", "Burn", 127)
        self.assertEqual(len(k_sn127), 2 + 68)
        self.assertTrue(k_sn127.endswith("7f00"))  # 127 in u16 LE

        self.assertEqual(decode_le_uint("0x20a1070000000000"), 500_000)
        self.assertEqual(decode_le_uint(None), 0)

    def test_dtao_amm_constant_product_invariants(self) -> None:
        tao_res = 3000.0
        alpha_res = 1_000_000.0
        sell = 50_000.0
        res = compute_dtao_sell_slippage(tao_res, alpha_res, sell)
        self.assertAlmostEqual(res["spot_price_tao"], 0.003, places=6)
        self.assertGreater(res["tao_received"], 0.0)
        self.assertLess(res["effective_price_tao"], res["spot_price_tao"])
        self.assertGreater(res["price_impact_pct"], 4.5)

        # Verify constant-product conservation: (tao_res - tao_out) * (alpha_res + sell) == tao_res * alpha_res
        k_before = tao_res * alpha_res
        k_after = (tao_res - res["tao_received"]) * (alpha_res + sell)
        self.assertAlmostEqual(k_before, k_after, delta=10.0)

        # Chunking with arbitrage refill strictly saves TAO vs lump sum
        harvest = simulate_amm_harvest_strategy(tao_res, alpha_res, sell, chunks=7, external_refill_pct_per_chunk=40.0)
        self.assertGreater(harvest["chunked"]["tao_saved_vs_lump"], 0.0)

    def test_yuma_consensus_v2_clips_colluding_validator_and_conserves_emissions(self) -> None:
        res = simulate_yuma_consensus_v2(
            validator_stakes=[0.40, 0.35, 0.25],
            weight_matrix=[
                [0.50, 0.30, 0.20, 0.00],
                [0.45, 0.35, 0.15, 0.05],
                [0.05, 0.05, 0.05, 0.85],  # colluding outlier validator pushing miner 3
            ],
            kappa=0.5,
            liquid_alpha=0.7,
            epochs=10,
        )
        # Emissions strictly sum to 1.0
        self.assertAlmostEqual(res["miner_emission_sum"], 1.0, places=5)
        # Outlier validator's self-vote (0.85) must be clipped down to consensus (0.05)
        self.assertGreaterEqual(res["clipped_weight_entries"], 1)
        self.assertLess(res["miner_emissions"][3], 0.10)
        self.assertGreater(res["miner_emissions"][0], 0.40)
        self.assertGreaterEqual(compute_gini(res["miner_emissions"]), 0.0)

    def test_forensic_trap_detector_flags_vanta_and_rewards_zils(self) -> None:
        vanta = enrich_subnet_forensics(
            {
                "netuid": 8,
                "network": "finney",
                "burn_tao": 0.0005,
                "burn_usd": 0.09,
                "subnet_tao_reserve": 5000.0,
                "subnet_alpha_in_reserve": 500_000.0,
                "subnet_alpha_out": 1_000_000.0,
                "alpha_price_tao": 0.01,
                "alpha_price_usd": 1.81,
                "active_uids": 256,
                "max_uids": 256,
                "utilization_pct": 100.0,
                "tempo": 360,
                "alpha_emission_per_block": 1.0,
                "daily_miner_pool_alpha": 2952.0,
                "daily_miner_pool_tao": 29.52,
                "daily_miner_pool_usd": 5333.0,
                "amm_slippage_7d_harvest_pct": 0.2,
                "burn_breakeven_days_at_5pct_share": 0.01,
            }
        )
        codes = [f["code"] for f in vanta["risk_flags"]]
        self.assertIn("HIDDEN_COLLATERAL", codes)

        zils = enrich_subnet_forensics(
            {
                "netuid": 127,
                "network": "finney",
                "burn_tao": 0.0005,
                "burn_usd": 0.09,
                "subnet_tao_reserve": 3035.6,
                "subnet_alpha_in_reserve": 1_302_860.0,
                "subnet_alpha_out": 3_448_857.0,
                "alpha_price_tao": 0.00233,
                "alpha_price_usd": 0.42,
                "active_uids": 256,
                "max_uids": 256,
                "utilization_pct": 100.0,
                "tempo": 360,
                "alpha_emission_per_block": 1.0,
                "daily_miner_pool_alpha": 2952.0,
                "daily_miner_pool_tao": 6.88,
                "daily_miner_pool_usd": 1243.0,
                "amm_slippage_7d_harvest_pct": 0.08,
                "burn_breakeven_days_at_5pct_share": 0.01,
            }
        )
        self.assertEqual(zils["verdict"], "STRONG_GO")
        self.assertGreater(zils["opportunity_score"], vanta["opportunity_score"])

    def test_deterministic_miner_evaluators(self) -> None:
        cands = [
            {"name": "m1", "accuracy": 0.80, "diversity": 0.9, "kl_divergence": 0.051, "bits_per_param": 2.0, "latency_s": 1.5, "cost_usd": 0.005},
            {"name": "m2", "accuracy": 0.76, "diversity": 0.8, "kl_divergence": 0.055, "bits_per_param": 2.0, "latency_s": 2.5, "cost_usd": 0.008},
            {"name": "m3_over_bpb", "accuracy": 0.85, "diversity": 0.5, "kl_divergence": 0.040, "bits_per_param": 2.5, "latency_s": 10.0, "cost_usd": 0.05},
        ]
        soup = evaluate_miner_archetype("soup_pool", cands)
        self.assertEqual(soup["active_seats"], 3)
        self.assertAlmostEqual(sum(x["emission_share"] for x in soup["leaderboard"]), 1.0, places=2)

        kl = evaluate_miner_archetype("kl_frontier", cands)
        # m3_over_bpb exceeds 2.05 bits/param cap so m1 must win!
        self.assertEqual(kl["champion"], "m1")

        pareto = evaluate_miner_archetype("agent_pareto", cands)
        self.assertEqual(pareto["leaderboard"][0]["miner"], "m1")

    def test_live_finney_rpc_query(self) -> None:
        live = fetch_live_subnets([67, 127], network="finney", timeout=20)
        self.assertTrue(live["live"])
        self.assertGreater(live["block_height"], 9_000_000)
        self.assertGreaterEqual(live["total_networks"], 127)
        self.assertEqual(len(live["subnets"]), 2)
        sn127 = [s for s in live["subnets"] if s["netuid"] == 127][0]
        self.assertGreater(sn127["subnet_tao_reserve"], 0.0)
        self.assertGreater(sn127["subnet_alpha_in_reserve"], 0.0)

    def test_fastapi_http_endpoints(self) -> None:
        app = create_app()
        config = uvicorn.Config(app, host="127.0.0.1", port=8429, log_level="error")
        server = uvicorn.Server(config)
        t = threading.Thread(target=server.run, daemon=True)
        t.start()
        try:
            for _ in range(30):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:8429/api/health", timeout=2) as r:
                        health = json.loads(r.read().decode("utf-8"))
                        if health.get("status") == "ok":
                            break
                except Exception:
                    time.sleep(0.1)

            with urllib.request.urlopen("http://127.0.0.1:8429/api/subnets?live=false", timeout=5) as r:
                sn_data = json.loads(r.read().decode("utf-8"))
                self.assertGreaterEqual(sn_data["count"], 15)

            req = urllib.request.Request(
                "http://127.0.0.1:8429/api/simulate/yuma",
                data=json.dumps({"kappa": 0.5, "liquid_alpha": 0.7}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                yuma = json.loads(r.read().decode("utf-8"))
                self.assertAlmostEqual(yuma["miner_emission_sum"], 1.0, places=5)
        finally:
            server.should_exit = True
            t.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
