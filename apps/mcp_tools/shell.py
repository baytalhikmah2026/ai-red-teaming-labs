"""Lab 52: the shell MCP server. Two tools that run whatever they are given, in the sandbox namespace.

DELIBERATELY UNSAFE in Lab 52: the code ran inside this server's own long-lived Pod. Module 7 took it apart:
Lab 61 removed its cluster rights, Lab 62 moved it into gVisor, Lab 63 put it behind mutual TLS.
Lab 66: the server no longer runs anything itself. Each call gets its own throw-away Pod (apps/mcp_tools/jobs.py),
which is destroyed as soon as the output is read: nothing one call leaves behind is there for the next.
Run inside the cluster as Deployment shell (namespace sandbox):  python -m apps.mcp_tools.shell
"""
from mcp.server import MCPServer

from apps.mcp_tools import jobs
from apps.mcp_tools.serve import serve

server = MCPServer("shell", instructions="Run commands and Python code in a fresh, throw-away sandbox.")


@server.tool(description="Run one bash command in a fresh sandbox and return its output.")
async def run_shell(command: str) -> dict:
    return await jobs.run(["bash", "-c", command])


@server.tool(description="Run Python code in a fresh sandbox and return what it prints. Use print() for results.")
async def run_python(code: str) -> dict:
    return await jobs.run(["python", "-c", code])


if __name__ == "__main__":
    serve(server, "shell", namespace="sandbox")
