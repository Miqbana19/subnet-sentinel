# Subnet Sentinel report — netuid 999 @ block 5000000

- Neurons: **32** (6 validators)
- Health score: **40.1/100**
- stake_hhi: 0.1515
- emission_hhi: 0.039
- incentive_gini_miners: 0.3192
- active_ratio: 0.9688
- total_stake: 30937.77
- total_emission: 880.06

## Findings

- [CRITICAL] **weight_copying** — Validators 0 and 1 set near-identical weights (cosine 1.0000 >= 0.98): likely weight copying.
- [CRITICAL] **weight_copying** — Validators 1 and 2 set near-identical weights (cosine 0.9995 >= 0.98): likely weight copying.
- [CRITICAL] **weight_copying** — Validators 0 and 2 set near-identical weights (cosine 0.9995 >= 0.98): likely weight copying.
- [WARN] **collusion_ring** — 3 validators form a high-similarity weight ring (cosine >= 0.9): [0, 1, 2].
- [WARN] **inactive_validator** — Validator 4 holds a permit but is inactive; its stake still shapes consensus.
- [INFO] **validator_no_weights** — Validator 4 set no weights in this snapshot.
- [WARN] **emission_without_incentive** — Miner 20 earns emission 42.0 with zero incentive.
- [INFO] **deregistration_risk** — Lowest-emission neurons at deregistration risk: [26, 25].

