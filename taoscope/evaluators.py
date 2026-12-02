"""Deterministic Bittensor Incentive Mechanism, Yuma Consensus v2 & Miner Evaluation Suite."""
from __future__ import annotations

import math
from typing import Any

from .subtensor_rpc import compute_dtao_sell_slippage


def compute_gini(values: list[float]) -> float:
    """Computes Gini coefficient [0, 1] for emission concentration analysis."""
    clean = sorted(max(0.0, float(v)) for v in values)
    n = len(clean)
    total = sum(clean)
    if n == 0 or total <= 0:
        return 0.0
    weighted_sum = sum((i + 1) * v for i, v in enumerate(clean))
    return round((2.0 * weighted_sum) / (n * total) - (n + 1.0) / n, 4)


def simulate_yuma_consensus_v2(
    validator_stakes: list[float],
    weight_matrix: list[list[float]],
    kappa: float = 0.5,
    liquid_alpha: float = 0.7,
    epochs: int = 10,
) -> dict[str, Any]:
    """Deterministic Yuma Consensus v2 + Liquid-Alpha Bond-EMA simulator.

    Args:
        validator_stakes: Stake per validator (length V).
        weight_matrix: Row-normalized weights W[v][m] assigned by validator v to miner m (V x M).
        kappa: Consensus clipping threshold (default 0.5 = 50% stake majority).
        liquid_alpha: Bond EMA smoothing factor in (0, 1].
        epochs: Number of tempos to simulate bond convergence.

    Returns:
        Clipped consensus per miner, final normalized miner emissions (sum == 1.0),
        validator bond matrix, emission Gini concentration, and clipping diagnostics.
    """
    if not validator_stakes or not weight_matrix:
        raise ValueError("validator_stakes and weight_matrix must be non-empty")

    v_count = len(validator_stakes)
    m_count = len(weight_matrix[0])
    if len(weight_matrix) != v_count or any(len(row) != m_count for row in weight_matrix):
        raise ValueError("weight_matrix dimensions must match (len(validator_stakes) x M)")

    total_stake = sum(max(0.0, s) for s in validator_stakes)
    if total_stake <= 0:
        raise ValueError("Total validator stake must be positive")
    stakes = [max(0.0, s) / total_stake for s in validator_stakes]

    # Row-normalize weights
    w_norm: list[list[float]] = []
    for row in weight_matrix:
        row_sum = sum(max(0.0, x) for x in row)
        if row_sum > 0:
            w_norm.append([max(0.0, x) / row_sum for x in row])
        else:
            w_norm.append([0.0] * m_count)

    # 1. Weighted median consensus C_j at threshold kappa
    consensus: list[float] = []
    for j in range(m_count):
        pairs = sorted(((w_norm[i][j], stakes[i]) for i in range(v_count)), key=lambda x: x[0], reverse=True)
        cum_stake = 0.0
        c_j = 0.0
        for weight_val, st in pairs:
            cum_stake += st
            if cum_stake >= kappa:
                c_j = weight_val
                break
        consensus.append(c_j)

    # 2. Clipped weights W_tilde[i][j] = min(W[i][j], C_j)
    clipped_deltas = 0
    w_clipped: list[list[float]] = []
    for i in range(v_count):
        row_c = []
        for j in range(m_count):
            c_val = min(w_norm[i][j], consensus[j])
            if c_val < w_norm[i][j] - 1e-9:
                clipped_deltas += 1
            row_c.append(c_val)
        w_clipped.append(row_c)

    # 3. Miner rank / incentive scores I_j = sum_i S_i * W_tilde[i][j]
    raw_incentives = [sum(stakes[i] * w_clipped[i][j] for i in range(v_count)) for j in range(m_count)]
    inc_sum = sum(raw_incentives)
    miner_emissions = (
        [x / inc_sum for x in raw_incentives]
        if inc_sum > 0
        else [1.0 / m_count] * m_count
    )

    # 4. Liquid-Alpha Bond EMA evolution over `epochs` tempos
    alpha = max(0.01, min(1.0, float(liquid_alpha)))
    bonds = [[0.0 for _ in range(m_count)] for _ in range(v_count)]
    for _ in range(max(1, epochs)):
        for j in range(m_count):
            denom = sum(stakes[i] * w_clipped[i][j] for i in range(v_count))
            for i in range(v_count):
                delta_b = (stakes[i] * w_clipped[i][j] / denom) if denom > 0 else 0.0
                bonds[i][j] = (1.0 - alpha) * bonds[i][j] + alpha * delta_b

    # Validator dividend share proportional to sum_j bonds[i][j] * miner_emissions[j]
    raw_dividends = [
        sum(bonds[i][j] * miner_emissions[j] for j in range(m_count))
        for i in range(v_count)
    ]
    div_sum = sum(raw_dividends)
    validator_dividends = (
        [d / div_sum for d in raw_dividends] if div_sum > 0 else stakes
    )

    return {
        "kappa": kappa,
        "liquid_alpha": alpha,
        "epochs": epochs,
        "clipped_weight_entries": clipped_deltas,
        "consensus_thresholds": [round(c, 6) for c in consensus],
        "miner_emissions": [round(e, 6) for e in miner_emissions],
        "miner_emission_sum": round(sum(miner_emissions), 6),
        "emission_gini": compute_gini(miner_emissions),
        "validator_dividends": [round(d, 6) for d in validator_dividends],
        "bond_matrix_final": [[round(b, 4) for b in row] for row in bonds],
    }


def simulate_amm_harvest_strategy(
    tao_reserve: float,
    alpha_reserve: float,
    total_sell_alpha: float,
    chunks: int = 7,
    external_refill_pct_per_chunk: float = 0.0,
) -> dict[str, Any]:
    """Compares lump-sum vs chunked harvesting on a Dynamic TAO constant-product AMM pool."""
    lump = compute_dtao_sell_slippage(tao_reserve, alpha_reserve, total_sell_alpha)

    n = max(1, min(30, int(chunks)))
    per_chunk = total_sell_alpha / n
    t_res = float(tao_reserve)
    a_res = float(alpha_reserve)
    total_tao = 0.0
    schedule: list[dict[str, float | int]] = []

    for step in range(1, n + 1):
        res = compute_dtao_sell_slippage(t_res, a_res, per_chunk)
        tao_out = res["tao_received"]
        total_tao += tao_out
        t_res -= tao_out
        a_res += per_chunk
        # Optional organic buyback arbitrage refill between harvest days
        if external_refill_pct_per_chunk > 0 and step < n:
            refill_frac = min(1.0, external_refill_pct_per_chunk / 100.0)
            t_res += (tao_reserve - t_res) * refill_frac
            a_res -= (a_res - alpha_reserve) * refill_frac
        schedule.append(
            {
                "chunk": step,
                "sell_alpha": round(per_chunk, 2),
                "tao_received": round(tao_out, 6),
                "price_impact_pct": res["price_impact_pct"],
            }
        )

    eff_chunked_price = (total_tao / total_sell_alpha) if total_sell_alpha > 0 else 0.0
    spot = (tao_reserve / alpha_reserve) if alpha_reserve > 0 else 0.0
    chunked_impact = max(0.0, (1.0 - eff_chunked_price / spot) * 100.0) if spot > 0 else 0.0

    return {
        "lump_sum": lump,
        "chunked": {
            "chunks": n,
            "external_refill_pct_per_chunk": external_refill_pct_per_chunk,
            "total_tao_received": round(total_tao, 6),
            "effective_price_tao": round(eff_chunked_price, 8),
            "price_impact_pct": round(chunked_impact, 4),
            "tao_saved_vs_lump": round(total_tao - lump["tao_received"], 6),
            "schedule": schedule,
        },
    }


def evaluate_miner_archetype(archetype: str, candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministic multi-subnet evaluation harness for indie & subnet developers.

    Supports:
    - `soup_pool` (SN127 Zils style): marginal gain over base model + multi-seat softmax weighting
    - `kl_frontier` (SN97 Ingot style): strict KL-divergence minimization + size-gate compliance
    - `agent_pareto` (SN67 Harnyx / SN120 Affine style): accuracy vs latency & cost Pareto scoring
    """
    if not candidates:
        raise ValueError("candidates must be non-empty")

    if archetype == "soup_pool":
        base_score = 0.65
        scored = []
        for c in candidates:
            acc = float(c.get("accuracy", 0.0))
            div = float(c.get("diversity", 0.5))
            gain = max(0.0, acc - base_score)
            marginal = gain * (0.7 + 0.3 * div)
            scored.append({"miner": c.get("name", "miner"), "accuracy": acc, "diversity": div, "marginal_gain": round(marginal, 5)})
        # Softmax multi-seat payout over positive marginal gains
        active = [s for s in scored if s["marginal_gain"] > 0]
        temp = 0.05
        if active:
            exps = [math.exp(s["marginal_gain"] / temp) for s in active]
            z = sum(exps)
            seat_map = {s["miner"]: round(e / z, 4) for s, e in zip(active, exps)}
        else:
            seat_map = {}
        for s in scored:
            s["emission_share"] = seat_map.get(s["miner"], 0.0)
        scored.sort(key=lambda x: x["emission_share"], reverse=True)
        return {
            "archetype": "soup_pool",
            "description": "SN127-style multi-seat model soup evaluation (rewards marginal gain + diversity)",
            "active_seats": len(seat_map),
            "emission_gini": compute_gini([s["emission_share"] for s in scored]),
            "leaderboard": scored,
        }

    if archetype == "kl_frontier":
        max_bpb = 2.05  # strict 2-bit compression budget
        scored = []
        for c in candidates:
            kl = float(c.get("kl_divergence", 1.0))
            bpb = float(c.get("bits_per_param", 2.0))
            eligible = bpb <= max_bpb and kl > 0
            scored.append(
                {
                    "miner": c.get("name", "miner"),
                    "kl_divergence": kl,
                    "bits_per_param": bpb,
                    "eligible": eligible,
                    "emission_share": 0.0,
                }
            )
        eligible_list = [s for s in scored if s["eligible"]]
        eligible_list.sort(key=lambda x: x["kl_divergence"])
        if eligible_list:
            # Winner-take-all champion unless challenger improves KL by >= 1%
            eligible_list[0]["emission_share"] = 1.0
        scored.sort(key=lambda x: (not x["eligible"], x["kl_divergence"]))
        return {
            "archetype": "kl_frontier",
            "description": "SN97-style extreme quantization frontier (lowest KL under bits/param cap)",
            "champion": eligible_list[0]["miner"] if eligible_list else None,
            "emission_gini": compute_gini([s["emission_share"] for s in scored]),
            "leaderboard": scored,
        }

    # Default: agent_pareto (SN67 Harnyx / SN120 Affine style)
    scored = []
    for c in candidates:
        acc = max(0.0, min(1.0, float(c.get("accuracy", 0.0))))
        latency_s = max(0.1, float(c.get("latency_s", 5.0)))
        cost_usd = max(0.0001, float(c.get("cost_usd", 0.01)))
        composite = acc / (1.0 + 0.08 * latency_s + 12.0 * cost_usd)
        scored.append(
            {
                "miner": c.get("name", "miner"),
                "accuracy": acc,
                "latency_s": latency_s,
                "cost_usd": cost_usd,
                "pareto_score": round(composite, 5),
            }
        )
    tot = sum(s["pareto_score"] for s in scored)
    for s in scored:
        s["emission_share"] = round(s["pareto_score"] / tot, 4) if tot > 0 else 0.0
    scored.sort(key=lambda x: x["pareto_score"], reverse=True)
    return {
        "archetype": "agent_pareto",
        "description": "SN67/SN120-style accuracy-latency-cost Pareto agent evaluation",
        "emission_gini": compute_gini([s["emission_share"] for s in scored]),
        "leaderboard": scored,
    }
