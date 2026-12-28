"""MCP server #1: a sandboxed filesystem. The agent can only see and write files inside day-24/out/."""

from pathlib import Path

from mcp.server.fastmcp import FastMCP

SANDBOX = Path(__file__).resolve().parents[2] / "out"
SANDBOX.mkdir(exist_ok=True)
mcp = FastMCP("files")


def _safe(name: str) -> Path:
    path = (SANDBOX / name).resolve()
    if SANDBOX.resolve() not in path.parents:
        raise ValueError("Only files inside the out/ folder are allowed.")
    return path


@mcp.tool()
def list_files() -> list[str]:
    """List the files in the shared out/ folder."""
    return sorted(p.name for p in SANDBOX.iterdir() if p.is_file())


@mcp.tool()
def read_file(name: str) -> str:
    """Read a text file from the out/ folder."""
    return _safe(name).read_text()


@mcp.tool()
def write_file(name: str, content: str) -> str:
    """Write (or overwrite) a text file in the out/ folder, for example a markdown report."""
    path = _safe(name)
    path.write_text(content)
    return f"Wrote {len(content)} characters to out/{path.name}"


if __name__ == "__main__":
    mcp.run()
