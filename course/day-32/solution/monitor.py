"""Day 32 solution: the service control room's live dashboard for the running service.

    uv run day-32/solution/monitor.py --max-p95 30 --max-error-rate 0.1
"""

import argparse
import time

import httpx
from rich.live import Live
from rich.table import Table


def render(m: dict | None, args, alerts: list[str]) -> Table:
    table = Table(title="📈 Vita live metrics", min_width=50)
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    if m is None:
        table.add_row("[red]service[/red]", "[red]DOWN[/red]")
    else:
        error_rate = m["errors"] / m["requests"] if m["requests"] else 0.0
        p95_style = "red" if m["p95_latency_s"] > args.max_p95 else "green"
        err_style = "red" if error_rate > args.max_error_rate else "green"
        table.add_row("Requests", str(m["requests"]))
        table.add_row("Error rate", f"[{err_style}]{error_rate:.0%}[/{err_style}]")
        table.add_row("Avg latency", f"{m['avg_latency_s']:.1f}s")
        table.add_row("p95 latency", f"[{p95_style}]{m['p95_latency_s']:.1f}s[/{p95_style}]")
        table.add_row("Tokens", f"{m['tokens']:,}")
        table.add_row("Est. cost", f"USD {m['est_cost_usd']:.4f}")
    for line in alerts[-3:]:
        table.add_row("[bold red]ALERT[/bold red]", line)
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8032")
    parser.add_argument("--max-p95", type=float, default=30)
    parser.add_argument("--max-error-rate", type=float, default=0.1)
    parser.add_argument("--every", type=float, default=2)
    args = parser.parse_args()
    alerts: list[str] = []
    with Live(render(None, args, alerts), refresh_per_second=2) as live:
        while True:
            try:
                m = httpx.get(f"{args.url}/metrics", timeout=5).json()
                if m["p95_latency_s"] > args.max_p95:
                    alerts.append(f"{time.strftime('%H:%M:%S')} p95 {m['p95_latency_s']:.1f}s > {args.max_p95:.0f}s")
                if m["requests"] and m["errors"] / m["requests"] > args.max_error_rate:
                    alerts.append(f"{time.strftime('%H:%M:%S')} error rate over {args.max_error_rate:.0%}")
            except httpx.HTTPError:
                m = None
                alerts.append(f"{time.strftime('%H:%M:%S')} service unreachable")
            live.update(render(m, args, alerts))
            time.sleep(args.every)
