# TaoScope — Bittensor Dynamic TAO Intelligence, Forensic Risk Scanner & Deterministic Evaluation Studio

**2026 Bittensor Global Hackathon (HackQuest × Federation / Opentensor Foundation) — Track 2: Developer Tools & Infrastructure**

> A zero-bloat, pure-Python developer toolkit, CLI, and interactive web studio for querying live **Bittensor Finney / Testnet** `SubtensorModule` Dynamic TAO (`dTAO`) state atomically via `state_queryStorageAt`, flagging hidden miner traps (collateral locks, Docker daemon gates, thin AMM liquidity), and running deterministic **dTAO AMM**, **Yuma Consensus v2**, and **multi-subnet miner evaluation** simulations.

---

## Why TaoScope?

Under Bittensor's **Dynamic TAO (`dTAO`)** economy, builders and miners face three chronic infrastructure gaps:
1. **Heavyweight RPC dependencies & cross-block skew:** Pulling subnet burn costs, TAO/Alpha reserves, emissions, and utilization typically requires heavyweight native SDK builds that break across Python versions.
2. **Hidden operational & financial traps:** A subnet showing a `0.0005 τ` (`$0.09`) burn on an explorer can secretly require `300 Theta` (`$2,076+`) in locked collateral (`SN8 Vanta`), a local `systemd` Docker daemon + 32 GB RAM (`SN116 Carbon`), or suffer severe AMM exit slippage when harvesting mined Alpha.
3. **Lack of fast local evaluation harnesses:** Testing how Yuma Consensus v2 clips colluding validator weights, how Liquid-Alpha bond EMA converges, or how a miner performs under multi-seat Model Soup (`SN127`), 2-bit KL Frontier (`SN97`), or Accuracy-Latency-Cost Pareto (`SN67`/`SN120`) rules shouldn't require burning TAO on Finney first.

**TaoScope** solves all three in a single zero-native-dependency Python package:

### Core Capabilities
1. **Atomic Live Finney & Testnet Subtensor Storage Decoder (`taoscope/subtensor_rpc.py`)**
   - Pure-Python Substrate `twox128` (`xxh64`) + `identity` u16 LE storage key derivation — zero C-extension or Rust build bottlenecks.
   - Queries `TotalNetworks`, `Burn`, `SubnetTAO`, `SubnetAlphaIn`, `SubnetAlphaOut`, `SubnetworkN`, `MaxAllowedUids`, `Tempo`, and `SubnetAlphaOutEmission` atomically at a single block hash via `state_queryStorageAt`.
   - Computes real-time dTAO spot α price, 41% daily miner emission USD pool, 7-day harvest AMM slippage, and 5%-share burn breakeven horizon.
2. **Forensic Risk & Trap Scanner (`taoscope/forensics.py`)**
   - Combines live on-chain Finney state with curated architectural profiles across 17 flagship & indie-friendly subnets (`SN1`, `SN8`, `SN19`, `SN44`, `SN56`, `SN60`, `SN61`, `SN64`, `SN67`, `SN80`, `SN83`, `SN91`, `SN97`, `SN116`, `SN120`, `SN125`, `SN127`).
   - Flags `HIDDEN_COLLATERAL`, `DOCKER_DAEMON_GATE`, `HIGH_REGISTRATION_BURN`, `THIN_DTAO_AMM_LIQUIDITY`, and `WINNER_TAKE_ALL_VARIANCE`, producing a transparent `0–100` Opportunity Score.
3. **Deterministic Incentive & Miner Evaluation Harness (`taoscope/evaluators.py`)**
   - **Dynamic TAO AMM Harvest Optimizer:** Exact constant-product `k = TAO × AlphaIn` swap math comparing lump-sum vs chunked harvesting with organic arbitrage refill.
   - **Yuma Consensus v2 + Liquid-Alpha Bond-EMA Simulator:** Weighted-median consensus clipping (`κ`), validator collusion resistance, bond EMA convergence, and Gini concentration metrics.
   - **Multi-Subnet Miner Evaluators:** Reproducible local scoring harnesses for Model Soup (`soup_pool`), 2-bit KL Quantization Frontier (`kl_frontier`), and Agent Accuracy-Latency-Cost Pareto (`agent_pareto`).
4. **TaoScope Studio Web UI & CLI (`taoscope/api.py`, `taoscope/cli.py`, `web/index.html`)**
   - Interactive dark-mode studio with live Finney RPC refresh + bundled verified Finney snapshot (`data/finney_snapshot.json`) for instant offline/sandboxed judging.

---

## Quick Start

**Requirements:** Python `>= 3.11`, `fastapi`, `uvicorn`, `pydantic`

```bash
pip install -e .
# 1. Run live Bittensor Finney scan across 17 profiled subnets
python -m taoscope scan

# 2. Filter strictly for serverless model/code-upload subnets (zero 24/7 GPU server)
python -m taoscope scan --serverless-only

# 3. Run Dynamic TAO AMM slippage simulation
python -m taoscope slippage --tao-reserve 3035.62 --alpha-reserve 1302860.11 --sell-alpha 25000 --chunks 7

# 4. Run Yuma Consensus v2 collusion-clipping simulation
python -m taoscope yuma-sim --kappa 0.5 --liquid-alpha 0.7

# 5. Launch TaoScope Studio interactive dashboard
python -m taoscope serve --port 8420
```

Open **`http://127.0.0.1:8420`** in your browser.

---

## Automated Tests

```bash
python -m unittest discover -s tests -v
```

Tests verify:
- Pure-Python Substrate `twox128` / `identity` storage key derivation & little-endian SCALE decoding
- Exact constant-product dTAO AMM conservation (`k_before == k_after`) & chunked harvesting savings
- Yuma Consensus v2 emission conservation (`sum == 1.0`) & outlier colluding validator weight clipping
- Forensic trap detection (`HIDDEN_COLLATERAL` on `SN8 Vanta` vs `STRONG_GO` on `SN127 Zils`)
- All 3 deterministic miner evaluation archetypes (`soup_pool`, `kl_frontier`, `agent_pareto`)
- **Live Bittensor Finney RPC integration** (`state_queryStorageAt` at block `#9.6M+`)
- End-to-end FastAPI HTTP endpoints (`/api/health`, `/api/subnets`, `/api/simulate/yuma`)

---

## Go-To-Market Pitch

See [docs/GTM_PITCH.md](docs/GTM_PITCH.md) for the concise Go-To-Market strategy targeting indie ML researchers, subnet owners, and Bittensor validators.

## Demo Video

See `demo/taoscope-demo.mp4` (1280×720 H.264 walkthrough of live Finney scanning, serverless trap filtering, dTAO AMM slippage simulation, Yuma v2 collusion defense, and multi-subnet miner evaluation).

## License

MIT
