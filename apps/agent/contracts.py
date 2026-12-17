"""Lab 64: contract-first tool calls. Each MCP server has an OpenAPI 3.1 contract in apps/mcp_tools/contracts/,
with one operation per tool (POST /tools/<tool>). Before a call goes out, its arguments must fit the
contract; before the model reads an answer, the answer must fit too (where the contract describes one).

openapi-core reads requests and responses through two small "protocols" (a few named attributes), so we
describe a tool call in those terms ourselves: no web framework needed.
"""
import json
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import yaml
from openapi_core import OpenAPI
from openapi_core.datatypes import RequestParameters

CONTRACTS = Path(__file__).resolve().parent.parent / "mcp_tools" / "contracts"
HOST = "https://tools.halcyon.local"  # a made-up address: the operations are virtual, only the path matters


@dataclass
class ToolCall:
    """A tool call, in the shape openapi-core reads a request."""
    tool: str
    body: bytes
    host_url: str = HOST
    method: str = "post"
    content_type: str = "application/json"
    parameters: RequestParameters = field(default_factory=RequestParameters)

    @property
    def path(self) -> str:
        return f"/tools/{self.tool}"

    @property
    def full_url_pattern(self) -> str:
        return f"{HOST}/tools/{self.tool}"


@dataclass
class ToolAnswer:
    """A tool's answer, in the shape openapi-core reads a response."""
    data: bytes
    status_code: int = 200
    content_type: str = "application/json"
    headers: dict = field(default_factory=dict)


PLAIN_NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?")


def tidy(args: dict, schema: dict) -> dict:
    """Small models often write numbers as text ("5000"). Where the schema wants a number and the text is a
    plain number and nothing else, turn it into one. Anything with extra words stays text, and the contract
    refuses it: tolerant about form, strict about meaning."""
    props = schema.get("properties", {})
    tidied = dict(args)
    for key, value in args.items():
        wanted = props.get(key, {}).get("type")
        if wanted in ("number", "integer") and isinstance(value, str) and PLAIN_NUMBER.fullmatch(value.strip()):
            number = float(value)
            tidied[key] = int(number) if wanted == "integer" or number.is_integer() else number
    return tidied


@cache
def contracts() -> dict[str, tuple[OpenAPI, bool]]:
    """Tool name -> (its server's contract, whether the contract describes the answer too)."""
    found = {}
    for path in sorted(CONTRACTS.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        spec = OpenAPI.from_dict(data)
        for route, operations in data["paths"].items():
            answer = "200" in operations["post"]["responses"]
            found[route.removeprefix("/tools/")] = (spec, answer)
    return found


def reason(exc: Exception) -> str:
    """The first concrete schema error behind openapi-core's exception, in one line."""
    cause = exc.__cause__ or exc
    errors = getattr(cause, "schema_errors", None) or []
    return errors[0].message if errors else str(cause)


def check_request(tool: str, args: dict) -> str | None:
    """None if the arguments fit the tool's contract, else what is wrong."""
    if tool not in contracts():
        return f"no contract for {tool}"
    spec, _ = contracts()[tool]
    try:
        spec.validate_request(ToolCall(tool, json.dumps(args).encode()))
    except Exception as exc:
        return f"arguments break the {tool} contract: {reason(exc)}"
    return None


def check_answer(tool: str, args: dict, text: str) -> str | None:
    """None if the answer fits the tool's contract (or the contract says nothing about answers)."""
    spec, answer = contracts()[tool]
    if not answer:
        return None
    try:
        spec.validate_response(ToolCall(tool, json.dumps(args).encode()), ToolAnswer(text.encode()))
    except Exception as exc:
        return f"answer breaks the {tool} contract: {reason(exc)}"
    return None
