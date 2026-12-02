"""Pure-Python Bittensor Finney & Testnet Subtensor JSON-RPC + SCALE Storage Decoder.

Zero heavy native dependencies: implements Substrate twox128 + identity u16 storage keys
directly over JSON-RPC batch HTTP calls to query live Dynamic TAO (dTAO) reserves, burn costs,
emissions, active UIDs, and tempo across Bittensor subnets.
"""
from __future__ import annotations

import json
import struct
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

FINNEY_RPC_URL = "https://entrypoint-finney.opentensor.ai:443"
TESTNET_RPC_URL = "https://test.finney.opentensor.ai:443"

RAO_PER_TAO = 1_000_000_000
BLOCKS_PER_DAY = 7_200  # 12s block time
MINER_EMISSION_SHARE = 0.41  # 41% of SubnetAlphaOutEmission goes to miners

# Pure-Python xxHash64 constants (used by Substrate twox128)
_P1 = 11400714785074694791
_P2 = 14029467366897019727
_P3 = 1609587929392839161
_P4 = 9650029242287828579
_P5 = 2870177450012600261
_MASK64 = (1 << 64) - 1


def _rotl64(x: int, r: int) -> int:
    return ((x << r) | (x >> (64 - r))) & _MASK64


def xxh64(data: bytes, seed: int = 0) -> int:
    """Reference-accurate 64-bit xxHash used for Substrate twox128 pallet/item keys."""
    n = len(data)
    p = 0
    if n >= 32:
        v1 = (seed + _P1 + _P2) & _MASK64
        v2 = (seed + _P2) & _MASK64
        v3 = seed & _MASK64
        v4 = (seed - _P1) & _MASK64
        while p <= n - 32:
            lane1, lane2, lane3, lane4 = struct.unpack_from("<QQQQ", data, p)
            p += 32
            v1 = (_rotl64((v1 + lane1 * _P2) & _MASK64, 31) * _P1) & _MASK64
            v2 = (_rotl64((v2 + lane2 * _P2) & _MASK64, 31) * _P1) & _MASK64
            v3 = (_rotl64((v3 + lane3 * _P2) & _MASK64, 31) * _P1) & _MASK64
            v4 = (_rotl64((v4 + lane4 * _P2) & _MASK64, 31) * _P1) & _MASK64
        h = (_rotl64(v1, 1) + _rotl64(v2, 7) + _rotl64(v3, 12) + _rotl64(v4, 18)) & _MASK64
        for v in (v1, v2, v3, v4):
            k = (_rotl64((v * _P2) & _MASK64, 31) * _P1) & _MASK64
            h = (((h ^ k) * _P1) + _P4) & _MASK64
    else:
        h = (seed + _P5) & _MASK64

    h = (h + n) & _MASK64
    while p <= n - 8:
        lane = struct.unpack_from("<Q", data, p)[0]
        p += 8
        k = (_rotl64((lane * _P2) & _MASK64, 31) * _P1) & _MASK64
        h = (_rotl64(h ^ k, 27) * _P1 + _P4) & _MASK64
    if p <= n - 4:
        lane = struct.unpack_from("<I", data, p)[0]
        p += 4
        h = (_rotl64(h ^ ((lane * _P1) & _MASK64), 23) * _P2 + _P3) & _MASK64
    while p < n:
        h = (_rotl64(h ^ ((data[p] * _P5) & _MASK64), 11) * _P1) & _MASK64
        p += 1

    h ^= h >> 33
    h = (h * _P2) & _MASK64
    h ^= h >> 29
    h = (h * _P3) & _MASK64
    h ^= h >> 32
    return h


def twox128(text: str) -> bytes:
    """Computes Substrate's 16-byte Twox128 hash = xxh64(seed=0) || xxh64(seed=1)."""
    raw = text.encode("utf-8")
    return struct.pack("<QQ", xxh64(raw, 0), xxh64(raw, 1))


def storage_key_plain(pallet: str, item: str) -> str:
    return "0x" + (twox128(pallet) + twox128(item)).hex()


def storage_key_netuid(pallet: str, item: str, netuid: int) -> str:
    """SubtensorModule map key for identity-hashed u16 netuid."""
    return "0x" + (twox128(pallet) + twox128(item) + struct.pack("<H", netuid)).hex()


def decode_le_uint(hex_val: str | None) -> int:
    if not hex_val or not isinstance(hex_val, str) or not hex_val.startswith("0x"):
        return 0
    raw = bytes.fromhex(hex_val[2:])
    return int.from_bytes(raw, "little") if raw else 0


@dataclass
class SubnetOnChainState:
    netuid: int
    network: str
    burn_tao: float
    burn_usd: float
    subnet_tao_reserve: float
    subnet_alpha_in_reserve: float
    subnet_alpha_out: float
    alpha_price_tao: float
    alpha_price_usd: float
    active_uids: int
    max_uids: int
    utilization_pct: float
    tempo: int
    alpha_emission_per_block: float
    daily_miner_pool_alpha: float
    daily_miner_pool_tao: float
    daily_miner_pool_usd: float
    amm_slippage_7d_harvest_pct: float
    burn_breakeven_days_at_5pct_share: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_dtao_sell_slippage(
    tao_reserve: float,
    alpha_reserve: float,
    sell_alpha: float,
) -> dict[str, float]:
    """Exact constant-product Dynamic TAO AMM swap math: k = tao_reserve * alpha_reserve.

    Selling `sell_alpha` into the subnet pool returns:
      tao_out = tao_reserve - k / (alpha_reserve + sell_alpha)
              = tao_reserve * sell_alpha / (alpha_reserve + sell_alpha)
    """
    if tao_reserve <= 0 or alpha_reserve <= 0 or sell_alpha <= 0:
        return {
            "spot_price_tao": 0.0,
            "effective_price_tao": 0.0,
            "tao_received": 0.0,
            "price_impact_pct": 0.0,
            "post_trade_price_tao": 0.0,
        }
    spot_price = tao_reserve / alpha_reserve
    tao_out = (tao_reserve * sell_alpha) / (alpha_reserve + sell_alpha)
    effective_price = tao_out / sell_alpha
    price_impact_pct = max(0.0, (1.0 - effective_price / spot_price) * 100.0)
    new_tao = tao_reserve - tao_out
    new_alpha = alpha_reserve + sell_alpha
    return {
        "spot_price_tao": round(spot_price, 8),
        "effective_price_tao": round(effective_price, 8),
        "tao_received": round(tao_out, 6),
        "price_impact_pct": round(price_impact_pct, 4),
        "post_trade_price_tao": round(new_tao / new_alpha, 8),
    }


def _rpc_call(rpc_url: str, method: str, params: list[Any], timeout: int = 20) -> Any:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
    req = urllib.request.Request(
        rpc_url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "TaoScope/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if "error" in data:
            raise RuntimeError(f"RPC {method} error: {data['error']}")
        return data.get("result")


def fetch_live_subnets(
    netuids: list[int],
    network: str = "finney",
    tao_usd_price: float = 180.68,
    timeout: int = 20,
) -> dict[str, Any]:
    """Queries live SubtensorModule storage atomically via `state_queryStorageAt` at a single block."""
    rpc_url = TESTNET_RPC_URL if network == "testnet" else FINNEY_RPC_URL

    chain_name = _rpc_call(rpc_url, "system_chain", [], timeout=timeout) or f"Bittensor-{network}"
    header = _rpc_call(rpc_url, "chain_getHeader", [], timeout=timeout) or {}
    block_height = int(header.get("number", "0x0"), 16)

    items = [
        "Burn",
        "SubnetTAO",
        "SubnetAlphaIn",
        "SubnetAlphaOut",
        "SubnetworkN",
        "MaxAllowedUids",
        "Tempo",
        "SubnetAlphaOutEmission",
    ]
    total_net_key = storage_key_plain("SubtensorModule", "TotalNetworks")
    all_keys: list[str] = [total_net_key]
    key_map: dict[str, tuple[int, str]] = {}
    for netuid in netuids:
        for item in items:
            k = storage_key_netuid("SubtensorModule", item, netuid)
            all_keys.append(k)
            key_map[k] = (netuid, item)

    # Atomic state_queryStorageAt query (single consistent block snapshot)
    query_res = _rpc_call(rpc_url, "state_queryStorageAt", [all_keys], timeout=timeout)
    changes = query_res[0].get("changes", []) if query_res else []

    total_networks = 0
    raw_by_subnet: dict[int, dict[str, int]] = {n: {} for n in netuids}
    for k, v in changes:
        if k == total_net_key:
            total_networks = decode_le_uint(v)
        elif k in key_map:
            netuid, item = key_map[k]
            raw_by_subnet[netuid][item] = decode_le_uint(v)

    subnets: list[SubnetOnChainState] = []
    for netuid in netuids:
        d = raw_by_subnet[netuid]
        burn_tao = d.get("Burn", 0) / RAO_PER_TAO
        tao_res = d.get("SubnetTAO", 0) / RAO_PER_TAO
        alpha_in = d.get("SubnetAlphaIn", 0) / RAO_PER_TAO
        alpha_out = d.get("SubnetAlphaOut", 0) / RAO_PER_TAO
        alpha_price_tao = (tao_res / alpha_in) if alpha_in > 0 else 0.0
        alpha_price_usd = alpha_price_tao * tao_usd_price
        active_uids = d.get("SubnetworkN", 0)
        max_uids = d.get("MaxAllowedUids", 256) or 256
        tempo = d.get("Tempo", 360)
        alpha_per_block = d.get("SubnetAlphaOutEmission", 0) / RAO_PER_TAO
        daily_miner_alpha = alpha_per_block * BLOCKS_PER_DAY * MINER_EMISSION_SHARE
        daily_miner_tao = daily_miner_alpha * alpha_price_tao
        daily_miner_usd = daily_miner_tao * tao_usd_price

        # Simulate selling 7 days of a 5%-share miner's alpha harvest on the dTAO AMM
        weekly_5pct_alpha = daily_miner_alpha * 0.05 * 7.0
        slip = compute_dtao_sell_slippage(tao_res, alpha_in, weekly_5pct_alpha)

        daily_5pct_usd = daily_miner_usd * 0.05
        breakeven_days = (
            round((burn_tao * tao_usd_price) / daily_5pct_usd, 2)
            if daily_5pct_usd > 0.01
            else None
        )

        subnets.append(
            SubnetOnChainState(
                netuid=netuid,
                network=network,
                burn_tao=round(burn_tao, 6),
                burn_usd=round(burn_tao * tao_usd_price, 2),
                subnet_tao_reserve=round(tao_res, 2),
                subnet_alpha_in_reserve=round(alpha_in, 2),
                subnet_alpha_out=round(alpha_out, 2),
                alpha_price_tao=round(alpha_price_tao, 6),
                alpha_price_usd=round(alpha_price_usd, 4),
                active_uids=active_uids,
                max_uids=max_uids,
                utilization_pct=round((active_uids / max_uids) * 100.0, 1),
                tempo=tempo,
                alpha_emission_per_block=round(alpha_per_block, 4),
                daily_miner_pool_alpha=round(daily_miner_alpha, 2),
                daily_miner_pool_tao=round(daily_miner_tao, 2),
                daily_miner_pool_usd=round(daily_miner_usd, 2),
                amm_slippage_7d_harvest_pct=slip["price_impact_pct"],
                burn_breakeven_days_at_5pct_share=breakeven_days,
            )
        )

    return {
        "network": network,
        "rpc_url": rpc_url,
        "chain_name": chain_name,
        "block_height": block_height,
        "total_networks": total_networks,
        "tao_usd_price": tao_usd_price,
        "queried_at": datetime.now(timezone.utc).isoformat(),
        "live": True,
        "subnets": [s.to_dict() for s in subnets],
    }
