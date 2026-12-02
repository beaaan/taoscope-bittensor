"""Forensic Multi-Subnet Architecture Profiles & Risk/Trap Scanner for Bittensor."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class SubnetForensicProfile:
    netuid: int
    name: str
    category: str
    deployment_mode: str  # "serverless-upload" | "24/7-gpu-miner" | "docker-required"
    payout_structure: str  # "multi-seat-soup" | "multi-lane" | "winner-take-all" | "continuous-proportional"
    hidden_collateral_usd: float
    docker_daemon_required: bool
    server_24x7_required: bool
    repo: str
    eval_archetype: str  # "soup_pool" | "kl_frontier" | "agent_pareto" | "time_series" | "vla_policy" | "general"
    forensic_notes: str


# Verified architectural intelligence for flagship & high-signal Bittensor subnets
SUBNET_PROFILES: dict[int, SubnetForensicProfile] = {
    1: SubnetForensicProfile(
        netuid=1,
        name="Apex",
        category="LLM Inference & Reasoning",
        deployment_mode="24/7-gpu-miner",
        payout_structure="continuous-proportional",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=True,
        repo="macrocosm-os/apex",
        eval_archetype="agent_pareto",
        forensic_notes="Flagship reasoning subnet; requires 24/7 low-latency serving infrastructure.",
    ),
    8: SubnetForensicProfile(
        netuid=8,
        name="Vanta (Taoshi PTN)",
        category="Proprietary Trading Signals",
        deployment_mode="24/7-gpu-miner",
        payout_structure="continuous-proportional",
        hidden_collateral_usd=2076.0,
        docker_daemon_required=False,
        server_24x7_required=True,
        repo="taoshidev/proprietary-trading-network",
        eval_archetype="general",
        forensic_notes="TRAP ALERT: Low Finney registration burn hides mandatory 300-Theta (~$2,076+) locked collateral requirement.",
    ),
    19: SubnetForensicProfile(
        netuid=19,
        name="Nineteen",
        category="Fast Inference",
        deployment_mode="24/7-gpu-miner",
        payout_structure="continuous-proportional",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=True,
        repo="rayonlabs/nineteen",
        eval_archetype="general",
        forensic_notes="High-throughput inference network; requires dedicated low-latency GPU workers.",
    ),
    44: SubnetForensicProfile(
        netuid=44,
        name="Score / TurboVision",
        category="Sports Computer Vision",
        deployment_mode="serverless-upload",
        payout_structure="continuous-proportional",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="score-technologies/turbovision",
        eval_archetype="general",
        forensic_notes="Deep dTAO liquidity; validators score uploaded CV models on sports manifest frames.",
    ),
    56: SubnetForensicProfile(
        netuid=56,
        name="Gradients",
        category="Decentralized Fine-Tuning",
        deployment_mode="24/7-gpu-miner",
        payout_structure="continuous-proportional",
        hidden_collateral_usd=0.0,
        docker_daemon_required=True,
        server_24x7_required=True,
        repo="rayonlabs/G.O.D",
        eval_archetype="general",
        forensic_notes="Continuous on-demand GPU fine-tuning jobs; requires persistent high-VRAM GPU servers.",
    ),
    60: SubnetForensicProfile(
        netuid=60,
        name="Bitsec.ai",
        category="Code Vulnerability Auditing",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="Bitsec-AI/sandbox",
        eval_archetype="agent_pareto",
        forensic_notes="Serverless sandboxed static/LLM code-audit agent scored against benchmark ground truth.",
    ),
    61: SubnetForensicProfile(
        netuid=61,
        name="RedTeam",
        category="Competitive Security Agents",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="RedTeamSubnet/RedTeam",
        eval_archetype="agent_pareto",
        forensic_notes="Deep dTAO pool; competitive programming & security challenge agent uploads.",
    ),
    64: SubnetForensicProfile(
        netuid=64,
        name="Chutes",
        category="Serverless AI Compute",
        deployment_mode="24/7-gpu-miner",
        payout_structure="continuous-proportional",
        hidden_collateral_usd=0.0,
        docker_daemon_required=True,
        server_24x7_required=True,
        repo="rayonlabs/chutes",
        eval_archetype="general",
        forensic_notes="Major decentralized GPU inference cluster; high TAO reserve depth.",
    ),
    67: SubnetForensicProfile(
        netuid=67,
        name="Harnyx",
        category="Autonomous Search & Tool Agents",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="harnyx/harnyx",
        eval_archetype="agent_pareto",
        forensic_notes="Pure Python agent upload evaluated deterministically on accuracy, latency, and tool-cost Pareto frontier.",
    ),
    80: SubnetForensicProfile(
        netuid=80,
        name="OpenRoboto",
        category="Robotics VLA Simulation",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="openroboto-ai/openroboto-subnet",
        eval_archetype="vla_policy",
        forensic_notes="Ultra-low burn; LingBot-VLA 2.0 simulation policy checkpoint uploads via CLI (no robot hardware needed).",
    ),
    83: SubnetForensicProfile(
        netuid=83,
        name="CliqueAI",
        category="Combinatorial Graph Optimization",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="toptensor/CliqueAI",
        eval_archetype="general",
        forensic_notes="Max-Clique combinatorial solver; pure algorithmic C++/Python edge without 24/7 GPU hosting.",
    ),
    91: SubnetForensicProfile(
        netuid=91,
        name="Cascade",
        category="Time-Series Foundation Models",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="TensorLink-AI/cascade",
        eval_archetype="time_series",
        forensic_notes="Multi-lane open weights (Toto2-4M 4M-param Lane D + MarketCast Lane C); zero 24/7 server.",
    ),
    97: SubnetForensicProfile(
        netuid=97,
        name="Ingot",
        category="Extreme LLM Quantization (2-bit)",
        deployment_mode="serverless-upload",
        payout_structure="winner-take-all",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="ingot-ai/ingot",
        eval_archetype="kl_frontier",
        forensic_notes="KL-divergence 2-bit GGUF quantization frontier (9B/27B kings); pure HuggingFace weight upload.",
    ),
    116: SubnetForensicProfile(
        netuid=116,
        name="Carbon",
        category="Physics FEM Simulation",
        deployment_mode="docker-required",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=True,
        server_24x7_required=False,
        repo="carbonphysicsai/Carbon",
        eval_archetype="general",
        forensic_notes="GATE ALERT: Control center requires local systemd Docker daemon + 32 GB RAM; incompatible with Dockerless Colab.",
    ),
    120: SubnetForensicProfile(
        netuid=120,
        name="Affine v2",
        category="RL Trajectory & Rollout Evaluation",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="AffineFoundation/affine",
        eval_archetype="agent_pareto",
        forensic_notes="High-emission RL rollout batch upload; watch Finney burn level before registering.",
    ),
    125: SubnetForensicProfile(
        netuid=125,
        name="Refinery",
        category="Pretraining Optimizers & Curricula",
        deployment_mode="serverless-upload",
        payout_structure="multi-lane",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="Barbariandev/refinery",
        eval_archetype="general",
        forensic_notes="Pure Python optimizer update rules & data curricula; validators run the GPU pretraining.",
    ),
    127: SubnetForensicProfile(
        netuid=127,
        name="Zils",
        category="Small Decision-Model Soup Pools",
        deployment_mode="serverless-upload",
        payout_structure="multi-seat-soup",
        hidden_collateral_usd=0.0,
        docker_daemon_required=False,
        server_24x7_required=False,
        repo="ooo-hq/zils",
        eval_archetype="soup_pool",
        forensic_notes="Ultra-low 0.0005 TAO burn; multi-seat model soup averaging pays multiple contributors daily (not winner-take-all!).",
    ),
}

DEFAULT_WATCHLIST_NETUIDS = sorted(SUBNET_PROFILES.keys())


def enrich_subnet_forensics(onchain: dict[str, Any]) -> dict[str, Any]:
    """Combines live on-chain Finney/Testnet storage data with forensic risk flags & opportunity scoring."""
    netuid = int(onchain["netuid"])
    prof = SUBNET_PROFILES.get(
        netuid,
        SubnetForensicProfile(
            netuid=netuid,
            name=f"Subnet #{netuid}",
            category="Unprofiled Subnet",
            deployment_mode="24/7-gpu-miner",
            payout_structure="continuous-proportional",
            hidden_collateral_usd=0.0,
            docker_daemon_required=False,
            server_24x7_required=True,
            repo="",
            eval_archetype="general",
            forensic_notes="Live on-chain metrics only; inspect subnet repository for collateral/hardware requirements.",
        ),
    )

    risk_flags: list[dict[str, str]] = []
    if prof.hidden_collateral_usd > 0:
        risk_flags.append(
            {
                "severity": "HIGH",
                "code": "HIDDEN_COLLATERAL",
                "message": f"Requires ~${prof.hidden_collateral_usd:,.0f} locked collateral beyond registration burn",
            }
        )
    if prof.docker_daemon_required:
        risk_flags.append(
            {
                "severity": "MEDIUM",
                "code": "DOCKER_DAEMON_GATE",
                "message": "Requires local Docker daemon (blocked on standard Colab/sandbox runners)",
            }
        )
    if onchain.get("burn_tao", 0.0) >= 0.5:
        risk_flags.append(
            {
                "severity": "MEDIUM",
                "code": "HIGH_REGISTRATION_BURN",
                "message": f"High burn barrier ({onchain['burn_tao']:.3f} TAO / ${onchain['burn_usd']:.2f})",
            }
        )
    if onchain.get("amm_slippage_7d_harvest_pct", 0.0) >= 3.0:
        risk_flags.append(
            {
                "severity": "MEDIUM",
                "code": "THIN_DTAO_AMM_LIQUIDITY",
                "message": f"7-day 5% harvest suffers {onchain['amm_slippage_7d_harvest_pct']:.2f}% AMM exit slippage",
            }
        )
    if prof.payout_structure == "winner-take-all":
        risk_flags.append(
            {
                "severity": "LOW",
                "code": "WINNER_TAKE_ALL_VARIANCE",
                "message": "High payout concentration: must beat reigning champion to capture emissions",
            }
        )

    # Composite Opportunity Score (0..100) for indie/research builders
    score = 50.0
    # 1. Pool size reward (log-like bounded bonus up to +25)
    daily_usd = float(onchain.get("daily_miner_pool_usd", 0.0))
    if daily_usd >= 10_000:
        score += 22
    elif daily_usd >= 3_000:
        score += 17
    elif daily_usd >= 1_000:
        score += 12
    elif daily_usd >= 300:
        score += 6
    else:
        score -= 10

    # 2. Serverless upload advantage
    if prof.deployment_mode == "serverless-upload":
        score += 15
    elif prof.deployment_mode == "docker-required":
        score -= 8
    else:
        score -= 5

    # 3. Multi-seat fairness bonus
    if prof.payout_structure == "multi-seat-soup":
        score += 10
    elif prof.payout_structure == "multi-lane":
        score += 6
    elif prof.payout_structure == "winner-take-all":
        score -= 4

    # 4. Burn efficiency
    burn_tao = float(onchain.get("burn_tao", 0.0))
    if burn_tao <= 0.01:
        score += 8
    elif burn_tao <= 0.15:
        score += 3
    elif burn_tao >= 0.5:
        score -= 12

    # 5. Penalties for hidden collateral & thin liquidity
    if prof.hidden_collateral_usd >= 500:
        score -= 28
    if float(onchain.get("amm_slippage_7d_harvest_pct", 0.0)) >= 3.0:
        score -= 10

    clamped_score = round(max(0.0, min(100.0, score)), 1)
    verdict = "STRONG_GO" if clamped_score >= 78 else ("GO" if clamped_score >= 62 else ("WATCH" if clamped_score >= 45 else "TRAP_OR_HEAVY"))

    return {
        **onchain,
        "profile": asdict(prof),
        "risk_flags": risk_flags,
        "opportunity_score": clamped_score,
        "verdict": verdict,
    }
