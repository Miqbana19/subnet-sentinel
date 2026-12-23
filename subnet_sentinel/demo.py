"""Synthetic subnet snapshot with planted anomalies, for demo + tests."""
from __future__ import annotations

import random


def demo_snapshot(seed: int = 7) -> dict:
    rng = random.Random(seed)
    neurons = []
    # 6 validators, 26 miners
    for uid in range(32):
        is_val = uid < 6
        neurons.append({
            "uid": uid,
            "hotkey": f"5Demo{uid:04d}",
            "stake": round(rng.uniform(2000, 9000) if is_val else rng.uniform(0, 400), 2),
            "trust": round(rng.uniform(0.6, 0.99), 3),
            "consensus": round(rng.uniform(0.5, 0.95), 3),
            "incentive": 0.0 if is_val else round(rng.uniform(0, 0.08), 4),
            "dividends": round(rng.uniform(0, 0.05), 4) if is_val else 0.0,
            "emission": round(rng.uniform(5, 60), 2),
            "validator_permit": is_val,
            "active": uid != 4,  # validator 4 inactive with permit
        })
    # miner 20: emission without incentive
    neurons[20]["incentive"] = 0.0
    neurons[20]["emission"] = 42.0

    weights: dict[str, dict[str, float]] = {}
    base = {str(m): round(rng.uniform(0.01, 0.2), 4) for m in range(6, 32)}
    weights["0"] = dict(base)
    weights["1"] = {k: round(v * rng.uniform(0.99, 1.01), 4) for k, v in base.items()}  # copy of 0
    weights["2"] = {k: round(v * rng.uniform(0.95, 1.05), 4) for k, v in base.items()}  # ring-ish
    for v in (3, 5):
        weights[str(v)] = {str(m): round(rng.uniform(0.01, 0.2), 4) for m in range(6, 32)}
    # validator 4 sets nothing (inactive)
    return {"netuid": 999, "block": 5_000_000, "neurons": neurons, "weights": weights}
