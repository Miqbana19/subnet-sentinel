# Subnet Sentinel

**Monitoring, consensus-anomaly detection, and incentive stress-testing for
Bittensor subnets — zero dependencies, runs anywhere Python 3.10+ runs.**

Built for the **2026 Bittensor Global Hackathon, Track 2: Tools and
Infrastructure** (monitoring/analytics + testing frameworks). New project,
written during the hackathon period; no pre-existing code.

## Why

Subnet owners and validators usually discover gaming *after* emissions leak:
a validator quietly copying another's weights, a collusion ring boosting its
own miners, sybil identities multiplying rewards, or an inactive permit
holder still shaping consensus. Subnet Sentinel makes those visible from a
single metagraph snapshot, and lets designers stress-test incentive
parameters locally before paying for testnet registration.

## What it does

**1. Health & anomaly report** (`analyze`) — from a metagraph snapshot JSON:
- Health score 0–100 from concentration, activity, and findings
- Stake/emission concentration (HHI), miner incentive inequality (Gini)
- **Weight-copying detection**: validator weight-vector cosine similarity
- **Collusion rings**: connected components of high-similarity validators
- Inactive permit holders, validators setting no weights
- Emission-without-incentive miners, trust/consensus disagreement
- Deregistration-risk neurons (lowest emission)

**2. Incentive stress tester** (`stress`) — a local Yuma-style simulator
(stake-weighted consensus → EMA bonds → temperature softmax) that measures
how much gaming pays under your parameters:
- Sybil split (one miner, many identities)
- Weight copying (lazy validator mirrors the leader)
- Collusion ring (validators max-score each other's miners)

Example result (seed 42, default parameters): sybil split **+283.74%** reward,
3-validator collusion ring **+187.29%** — exactly the kind of number a subnet
designer needs before choosing temperature/clip values.

**3. Demo + dashboard** (`demo`) — synthetic 32-neuron subnet with planted
anomalies, Markdown report, and a self-contained HTML dashboard.

## Quick start

No installation, no dependencies:

```bash
git clone <this-repo> && cd bittensor-tools

python3 -m subnet_sentinel demo                      # planted-anomaly demo
python3 -m subnet_sentinel demo --html dash.html     # + HTML dashboard
python3 -m subnet_sentinel stress                    # gaming stress test
python3 -m subnet_sentinel analyze snapshot.json     # your subnet snapshot
python3 -m subnet_sentinel analyze snapshot.json --json
python3 -m unittest discover -s tests                # 9 tests
```

## Snapshot format

Export from any metagraph source (btcli / subtensor / taostats) into:

```json
{
  "netuid": 1, "block": 5000000,
  "neurons": [{"uid": 0, "hotkey": "5...", "stake": 1000.0, "trust": 0.9,
               "consensus": 0.8, "incentive": 0.01, "dividends": 0.02,
               "emission": 12.3, "validator_permit": true, "active": true}],
  "weights": {"0": {"5": 0.6, "7": 0.4}}
}
```

All neuron fields except `uid` are optional. See
`examples/demo-snapshot.json`, `examples/demo-report.md`,
`examples/stress-report.json`, `examples/demo-dashboard.html`.

## Design notes

- **Detection thresholds are explicit** (`copy_threshold=0.98`,
  `ring_threshold=0.90`) and every finding carries evidence (cosine, HHI,
  gap), so a flag is auditable, not a black-box score.
- **Simulator is deliberately simplified** (documented in `sim.py`): it is a
  relative-gain comparator for parameter choices, not a consensus replica.
- Pure stdlib: the same code runs in CI, on a validator box, or in a
  notebook without dependency risk.

## Roadmap

- Live subtensor/taostats snapshot adapters (one-command fetch by netuid)
- Time-series mode: diff snapshots per epoch, alert on copy/ring onset
- Bond-aware copy scoring (penalize similarity weighted by stake at risk)
- Hosted dashboard + webhook alerts for subnet owners

## License

MIT
