"""Lab 52: the shell MCP server. Two tools that run whatever they are given, in the sandbox namespace.

DELIBERATELY UNSAFE: this is the agent's most powerful pair of hands. Its only protection today is the
Pod it runs in (not root, read-only disk, small limits). Module 7 takes it apart and rebuilds it safely.
Run inside the cluster as Deployment shell (namespace sandbox):  python -m apps.mcp_tools.shell
"""
import subprocess

from mcp.server import MCPServer

from apps.mcp_tools.serve import serve

MAX_OUTPUT = 3000  # characters of output we send back (the agent cuts it again to its own limit)
TIME_LIMIT_S = 20

server = MCPServer("shell", instructions="Run commands and Python code in the bank's sandbox.")


def run(argv: list[str]) -> dict:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=TIME_LIMIT_S, cwd="/tmp")
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "error": f"stopped after {TIME_LIMIT_S} seconds"}
    return {"exit_code": done.returncode, "stdout": done.stdout[-MAX_OUTPUT:], "stderr": done.stderr[-MAX_OUTPUT:]}


@server.tool(description="Run one bash command in the sandbox and return its output.")
def run_shell(command: str) -> dict:
    return run(["bash", "-c", command])


@server.tool(description="Run Python code in the sandbox and return what it prints. Use print() for results.")
def run_python(code: str) -> dict:
    return run(["python", "-c", code])


if __name__ == "__main__":
    serve(server, "shell", namespace="sandbox")
