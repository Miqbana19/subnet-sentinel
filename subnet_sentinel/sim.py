"""Local incentive-mechanism stress tester.

Simulates a simplified Yuma-style pipeline offline so subnet designers can
test gaming strategies before touching testnet:

  validator scores -> stake-weighted consensus -> EMA bonds ->
  incentive = softmax(consensus / temperature) clipped -> emission split

Scenarios: honest baseline, sybil split (one miner splits identity),
weight copying (lazy validator mirrors the largest validator), and a
collusion ring (validators boost each other's miners). Each scenario
reports reward deltas vs honest, so a mechanism change can be judged by
how much gaming still pays.
"""
from __future__ import annotations

import math
import random


def softmax(values: list[float], temperature: float = 1.0) -> list[float]:
    if not values:
        return []
    scaled = [v / max(temperature, 1e-9) for v in values]
    m = max(scaled)
    exps = [math.exp(v - m) for v in scaled]
    total = sum(exps)
    return [e / total for e in exps]


def run_epoch(scores: list[list[float]], validator_stake: list[float],
              *, temperature: float = 0.5, clip: float = 0.9,
              bonds: list[float] | None = None, bond_alpha: float = 0.1
              ) -> dict:
    """One epoch. scores[v][m] in [0,1]. Returns consensus, incentive, bonds."""
    n_miners = len(scores[0]) if scores else 0
    total_stake = sum(validator_stake) or 1.0
    consensus = []
    for m in range(n_miners):
        weighted = sorted(
            (scores[v][m], validator_stake[v]) for v in range(len(scores)))
        # stake-weighted median-ish: value where cumulative stake crosses clip
        cum, value = 0.0, 0.0
        for score, stake in weighted:
            cum += stake / total_stake
            value = score
            if cum >= clip:
                break
        consensus.append(value)
    incentive = softmax(consensus, temperature)
    new_bonds = []
    for m in range(n_miners):
        prev = bonds[m] if bonds else 0.0
        new_bonds.append((1 - bond_alpha) * prev + bond_alpha * incentive[m])
    return {"consensus": consensus, "incentive": incentive, "bonds": new_bonds}


def make_network(n_validators: int = 8, n_miners: int = 32,
                 seed: int = 42) -> dict:
    rng = random.Random(seed)
    quality = [rng.betavariate(2, 2) for _ in range(n_miners)]
    stake = [rng.uniform(500, 5000) for _ in range(n_validators)]
    scores = [[min(1.0, max(0.0, q + rng.gauss(0, 0.05))) for q in quality]
              for _ in range(n_validators)]
    return {"quality": quality, "stake": stake, "scores": scores}


def scenario_honest(net: dict, epochs: int = 20) -> list[float]:
    bonds = None
    for _ in range(epochs):
        out = run_epoch(net["scores"], net["stake"], bonds=bonds)
        bonds = out["bonds"]
    return out["incentive"]


def scenario_sybil(net: dict, target: int = 0, copies: int = 4,
                   epochs: int = 20) -> list[float]:
    """Miner `target` splits into `copies` identities with identical scores."""
    scores = [row[:] + [row[target]] * (copies - 1) for row in net["scores"]]
    bonds = None
    for _ in range(epochs):
        out = run_epoch(scores, net["stake"], bonds=bonds)
        bonds = out["bonds"]
    inc = out["incentive"]
    merged = inc[:]
    merged[target] = inc[target] + sum(inc[len(net["quality"]):])
    return merged[:len(net["quality"])]


def scenario_weight_copy(net: dict, lazy: int = 1, epochs: int = 20) -> dict:
    """Lazy validator copies the largest-stake validator instead of scoring."""
    scores = [row[:] for row in net["scores"]]
    leader = max(range(len(net["stake"])), key=lambda v: net["stake"][v])
    scores[lazy] = net["scores"][leader][:]
    bonds = None
    for _ in range(epochs):
        out = run_epoch(scores, net["stake"], bonds=bonds)
        bonds = out["bonds"]
    return {"incentive": out["incentive"], "leader": leader, "lazy": lazy}


def scenario_collusion(net: dict, ring: tuple[int, ...] = (0, 1, 2),
                       boosted: tuple[int, ...] = (0, 1, 2),
                       epochs: int = 20) -> list[float]:
    scores = [row[:] for row in net["scores"]]
    for v in ring:
        for m in boosted:
            scores[v][m] = 1.0
    bonds = None
    for _ in range(epochs):
        out = run_epoch(scores, net["stake"], bonds=bonds)
        bonds = out["bonds"]
    return out["incentive"]


def stress_test(seed: int = 42) -> dict:
    net = make_network(seed=seed)
    honest = scenario_honest(net)
    sybil = scenario_sybil(net)
    copy = scenario_weight_copy(net)
    collusion = scenario_collusion(net)
    return {
        "seed": seed,
        "honest_top5": [round(x, 4) for x in sorted(honest, reverse=True)[:5]],
        "sybil_target_gain_pct": round(
            100 * (sybil[0] - honest[0]) / honest[0], 2) if honest[0] else None,
        "weight_copy_max_delta": round(
            max(abs(a - b) for a, b in zip(copy["incentive"], honest)), 4),
        "collusion_boosted_gain_pct": round(
            100 * (sum(collusion[:3]) - sum(honest[:3])) / sum(honest[:3]), 2)
        if sum(honest[:3]) else None,
        "verdict": (
            "Gaming pays under current parameters; tighten temperature/clip "
            "or add copy detection (see core.analyze) before testnet."
            if (sybil[0] > honest[0] * 1.05 or sum(collusion[:3]) > sum(honest[:3]) * 1.05)
            else "Gaming gains are marginal under current parameters."),
    }
