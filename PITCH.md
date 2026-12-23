# Subnet Sentinel — pitch (Track 2: Tools and Infrastructure)

**Problem.** Every subnet pays for gaming it cannot see: weight-copying
validators free-ride on honest scoring, collusion rings redirect emissions,
sybil miners multiply rewards, inactive permit holders still shape
consensus. Owners typically find out from community drama, not data.

**Product.** One zero-dependency Python tool with two halves:
1. **Monitor** — metagraph snapshot in, auditable health report out:
   concentration (HHI/Gini), weight-copy cosine detection, collusion-ring
   components, inactive permits, emission anomalies, deregistration risk.
2. **Stress tester** — local Yuma-style simulator that prices gaming
   strategies (sybil, copy, collusion) under candidate incentive parameters
   before testnet registration costs anything.

**Proof.** Demo subnet with planted anomalies: all detected, health 40.1/100.
Stress test seed 42: sybil +283.74%, collusion +187.29% under defaults —
concrete numbers to tune temperature/clip against. 9 unit tests, stdlib only.

**Who pays.** Subnet owners (health alerts, pre-launch parameter tuning),
validators (prove independence, catch copiers), subnet incubators screening
teams. Freemium: CLI open-source MIT; hosted time-series dashboard + alerts
as the paid tier.

**Why Bittensor.** The anomalies only exist because emissions follow
stake-weighted consensus; the tool is native to that mechanism and improves
every subnet that adopts it — better incentive hygiene network-wide.

**Roadmap.** Live snapshot adapters → epoch-diff alerting → stake-weighted
copy scoring → hosted dashboard.
