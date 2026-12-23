"""CLI: python -m subnet_sentinel {demo|analyze|stress} ..."""
from __future__ import annotations

import argparse
import html
import json
import sys

from .core import analyze, render_markdown
from .demo import demo_snapshot
from .sim import stress_test


def render_html(report) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(f.severity)}</td><td>{html.escape(f.kind)}</td>"
        f"<td>{html.escape(f.message)}</td></tr>" for f in report.findings)
    metrics = "".join(f"<li>{html.escape(k)}: {v}</li>"
                      for k, v in report.metrics.items())
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>Subnet Sentinel — netuid {report.netuid}</title>
<style>body{{font-family:system-ui;margin:2rem;background:#0b1020;color:#e6e9f5}}
table{{border-collapse:collapse}}td{{border:1px solid #334;padding:.4rem .6rem}}
.score{{font-size:2.5rem;font-weight:700}}</style></head><body>
<h1>Subnet Sentinel</h1><p>netuid {report.netuid} @ block {report.block} ·
{report.neuron_count} neurons · {report.validator_count} validators</p>
<p class="score">{report.health_score:.1f}/100</p><ul>{metrics}</ul>
<table><tr><td><b>Severity</b></td><td><b>Kind</b></td><td><b>Finding</b></td></tr>
{rows}</table></body></html>"""


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="subnet-sentinel")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="analyze a synthetic subnet with planted anomalies")
    d.add_argument("--html", metavar="PATH", help="also write an HTML dashboard")
    a = sub.add_parser("analyze", help="analyze a metagraph snapshot JSON file")
    a.add_argument("path")
    a.add_argument("--json", action="store_true")
    a.add_argument("--html", metavar="PATH")
    s = sub.add_parser("stress", help="run incentive gaming stress tests")
    s.add_argument("--seed", type=int, default=42)
    args = p.parse_args(argv)

    if args.cmd == "stress":
        print(json.dumps(stress_test(args.seed), indent=2))
        return 0
    snapshot = demo_snapshot() if args.cmd == "demo" else json.load(open(args.path))
    report = analyze(snapshot)
    if getattr(args, "json", False):
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render_markdown(report))
    if getattr(args, "html", None):
        with open(args.html, "w") as fh:
            fh.write(render_html(report))
        print(f"dashboard written to {args.html}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
