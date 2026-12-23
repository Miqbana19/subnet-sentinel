"""Subnet Sentinel core analytics.

Pure-stdlib analysis of a Bittensor metagraph snapshot: health scoring,
concentration metrics, and consensus-anomaly detection (weight copying,
collusion rings, inactive permit holders, emission/incentive divergence,
deregistration risk).

Snapshot format (JSON):
{
  "netuid": 1, "block": 1234567,
  "neurons": [{"uid":0,"hotkey":"5...","stake":1000.0,"trust":0.9,
               "consensus":0.8,"incentive":0.01,"dividends":0.02,
               "emission":12.3,"validator_permit":true,"active":true}],
  "weights": {"0": {"5": 0.6, "7": 0.4}}   // validator uid -> miner uid -> weight
}
All fields except uid are optional; missing values default to 0/False.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


def _f(neuron: dict, key: str) -> float:
    try:
        return float(neuron.get(key, 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def normalize_weights(weights: dict) -> dict[int, dict[int, float]]:
    """Accept {validator: {miner: w}} with str or int keys; L1-normalize rows."""
    out: dict[int, dict[int, float]] = {}
    for v, row in (weights or {}).items():
        clean = {int(m): float(w) for m, w in row.items() if float(w) > 0}
        total = sum(clean.values())
        if total > 0:
            out[int(v)] = {m: w / total for m, w in clean.items()}
    return out


def cosine(a: dict[int, float], b: dict[int, float]) -> float:
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def hhi(values: list[float]) -> float:
    """Herfindahl-Hirschman concentration index in [0,1]."""
    total = sum(values)
    if total <= 0:
        return 0.0
    return sum((v / total) ** 2 for v in values)


def gini(values: list[float]) -> float:
    vals = sorted(v for v in values if v >= 0)
    n, total = len(vals), sum(vals)
    if n == 0 or total == 0:
        return 0.0
    cum = sum((i + 1) * v for i, v in enumerate(vals))
    return (2 * cum) / (n * total) - (n + 1) / n


@dataclass
class Finding:
    severity: str  # info | warn | critical
    kind: str
    message: str
    uids: list[int] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)


@dataclass
class Report:
    netuid: int | None
    block: int | None
    neuron_count: int
    validator_count: int
    health_score: float  # 0..100
    metrics: dict
    findings: list[Finding]

    def to_dict(self) -> dict:
        return {
            "netuid": self.netuid, "block": self.block,
            "neuron_count": self.neuron_count,
            "validator_count": self.validator_count,
            "health_score": round(self.health_score, 2),
            "metrics": self.metrics,
            "findings": [vars(f) for f in self.findings],
        }


def analyze(snapshot: dict, *, copy_threshold: float = 0.98,
            ring_threshold: float = 0.90) -> Report:
    neurons = snapshot.get("neurons", [])
    weights = normalize_weights(snapshot.get("weights", {}))
    by_uid = {int(n["uid"]): n for n in neurons}
    validators = [n for n in neurons if n.get("validator_permit")]
    miners = [n for n in neurons if not n.get("validator_permit")]
    findings: list[Finding] = []

    stakes = [_f(n, "stake") for n in neurons]
    emissions = [_f(n, "emission") for n in neurons]
    incentives = [_f(n, "incentive") for n in miners]
    metrics = {
        "stake_hhi": round(hhi(stakes), 4),
        "emission_hhi": round(hhi(emissions), 4),
        "incentive_gini_miners": round(gini(incentives), 4),
        "active_ratio": round(
            sum(1 for n in neurons if n.get("active", True)) / len(neurons), 4)
        if neurons else 0.0,
        "total_stake": round(sum(stakes), 4),
        "total_emission": round(sum(emissions), 4),
    }

    # --- concentration -------------------------------------------------
    if metrics["stake_hhi"] > 0.25:
        findings.append(Finding("warn", "stake_concentration",
            f"Stake HHI {metrics['stake_hhi']} > 0.25: a few holders dominate consensus weight.",
            evidence={"hhi": metrics["stake_hhi"]}))
    if metrics["emission_hhi"] > 0.25:
        findings.append(Finding("warn", "emission_concentration",
            f"Emission HHI {metrics['emission_hhi']} > 0.25: rewards concentrated in few neurons.",
            evidence={"hhi": metrics["emission_hhi"]}))

    # --- weight copying / collusion ------------------------------------
    v_uids = sorted(weights)
    sims: dict[tuple[int, int], float] = {}
    for i, a in enumerate(v_uids):
        for b in v_uids[i + 1:]:
            sims[(a, b)] = cosine(weights[a], weights[b])
    for (a, b), sim in sorted(sims.items(), key=lambda kv: -kv[1]):
        if sim >= copy_threshold:
            findings.append(Finding("critical", "weight_copying",
                f"Validators {a} and {b} set near-identical weights "
                f"(cosine {sim:.4f} >= {copy_threshold}): likely weight copying.",
                uids=[a, b], evidence={"cosine": round(sim, 4)}))
    # collusion rings: connected components over ring_threshold edges,
    # excluding pairs already flagged as direct copies only if ring > 2.
    parent = {u: u for u in v_uids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for (a, b), sim in sims.items():
        if sim >= ring_threshold:
            parent[find(a)] = find(b)
    rings: dict[int, list[int]] = {}
    for u in v_uids:
        rings.setdefault(find(u), []).append(u)
    for members in rings.values():
        if len(members) >= 3:
            findings.append(Finding("warn", "collusion_ring",
                f"{len(members)} validators form a high-similarity weight ring "
                f"(cosine >= {ring_threshold}): {sorted(members)}.",
                uids=sorted(members)))

    # --- validator behaviour -------------------------------------------
    for n in validators:
        uid = int(n["uid"])
        if not n.get("active", True):
            findings.append(Finding("warn", "inactive_validator",
                f"Validator {uid} holds a permit but is inactive; its stake still shapes consensus.",
                uids=[uid]))
        if uid not in weights:
            findings.append(Finding("info", "validator_no_weights",
                f"Validator {uid} set no weights in this snapshot.", uids=[uid]))

    # --- miner anomalies -------------------------------------------------
    for n in miners:
        uid = int(n["uid"])
        if n.get("active", True) and _f(n, "incentive") == 0 and _f(n, "emission") > 0:
            findings.append(Finding("warn", "emission_without_incentive",
                f"Miner {uid} earns emission {_f(n,'emission')} with zero incentive.",
                uids=[uid]))
        if _f(n, "trust") > 0 and _f(n, "consensus") > 0:
            gap = abs(_f(n, "trust") - _f(n, "consensus"))
            if gap > 0.5:
                findings.append(Finding("info", "trust_consensus_gap",
                    f"Neuron {uid} trust/consensus gap {gap:.2f}: validators disagree sharply on it.",
                    uids=[uid], evidence={"gap": round(gap, 3)}))

    # --- deregistration risk: bottom-ranked by emission ------------------
    if len(neurons) >= 16:
        ranked = sorted(neurons, key=lambda n: _f(n, "emission"))
        bottom = [int(n["uid"]) for n in ranked[:max(1, len(neurons) // 16)]]
        findings.append(Finding("info", "deregistration_risk",
            f"Lowest-emission neurons at deregistration risk: {bottom}.",
            uids=bottom))

    # --- health score ------------------------------------------------------
    score = 100.0
    score -= 40 * metrics["stake_hhi"]
    score -= 30 * metrics["emission_hhi"]
    score -= 20 * (1 - metrics["active_ratio"])
    score -= sum({"critical": 12, "warn": 5, "info": 1}[f.severity]
                 for f in findings if f.kind != "deregistration_risk")
    score = max(0.0, min(100.0, score))

    return Report(snapshot.get("netuid"), snapshot.get("block"),
                  len(neurons), len(validators), score, metrics, findings)


def render_markdown(report: Report) -> str:
    lines = [
        f"# Subnet Sentinel report — netuid {report.netuid} @ block {report.block}",
        "",
        f"- Neurons: **{report.neuron_count}** ({report.validator_count} validators)",
        f"- Health score: **{report.health_score:.1f}/100**",
    ]
    for k, v in report.metrics.items():
        lines.append(f"- {k}: {v}")
    lines += ["", "## Findings", ""]
    if not report.findings:
        lines.append("No anomalies detected.")
    for f in report.findings:
        lines.append(f"- [{f.severity.upper()}] **{f.kind}** — {f.message}")
    return "\n".join(lines) + "\n"
