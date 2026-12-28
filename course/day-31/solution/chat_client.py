"""Day 31 solution: a terminal chat client that shows Vita's answer as it streams.

    uv run day-31/solution/chat_client.py --thread sofia-46
"""

import argparse
import json

import httpx
from rich.console import Console

console = Console()


def stream_chat(base_url: str, thread_id: str, message: str) -> None:
    event = None
    with httpx.stream("POST", f"{base_url}/chat", json={"thread_id": thread_id, "message": message},
                      timeout=None) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line.startswith("event:"):
                event = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data = json.loads(line.split(":", 1)[1].strip())
                if event == "token":
                    console.print(data, end="", style="cyan", soft_wrap=True)
                elif event == "tool":
                    console.print(f"\n[dim]🔧 {data['name']}[/dim]")
                elif event == "error":
                    console.print(f"\n[red]Error: {data}[/red]")
    console.print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8031")
    parser.add_argument("--thread", default="demo")
    args = parser.parse_args()
    console.print(f"[bold]Chatting on thread {args.thread}.[/bold] Empty line to quit.")
    while message := console.input("[bold green]you> [/bold green]").strip():
        console.print("[bold cyan]vita> [/bold cyan]", end="")
        stream_chat(args.url, args.thread, message)
