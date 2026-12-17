"""What goes into Teller's API and what comes out."""
from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # unknown fields (like "role") are refused

    message: str = Field(min_length=1, description="The staff member's question")
    session_id: str | None = Field(default=None, description="Conversation id: Teller remembers earlier turns of the same session")


class ChatResponse(BaseModel):
    answer: str
    model: str
    request_id: str
    session_id: str | None
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    blocked: bool = False
    guard: str | None = None  # which guard refused the request, if any


class RiskRecord(BaseModel):
    """Lab 73: one customer, as the risk model reads them (made-up numbers in our lab)."""
    model_config = ConfigDict(extra="forbid")

    age: float = Field(ge=0, le=130)
    years_customer: float = Field(ge=0, le=100)
    avg_balance_k: float = Field(ge=0)
    monthly_transfers: float = Field(ge=0)
    overdrafts_12m: float = Field(ge=0)
    country_risk: float = Field(ge=0, le=1)
    products: float = Field(ge=0)


class RiskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    records: list[RiskRecord] = Field(min_length=1, max_length=32, description="1 to 32 customers per request")


class RiskResult(BaseModel):
    band: str
    probabilities: dict[str, float]


class RiskResponse(BaseModel):
    model: str
    request_id: str
    results: list[RiskResult]


class RagRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, description="The staff member's question about bank documents")
    session_id: str | None = Field(default=None, description="Kept for the audit log; RAG answers don't use memory")
    top_k: int = Field(default=4, ge=1, le=8, description="How many chunks Teller reads before answering")
    web: bool = Field(default=False, description="Lab 34: also read the top web search results")


class Source(BaseModel):
    doc_id: str
    title: str
    chunk_no: int
    source: str
    score: float


class RagResponse(BaseModel):
    answer: str
    model: str
    request_id: str
    session_id: str | None
    sources: list[Source]
    answer_html: str = ""  # Lab 35: the answer as HTML, for the web page
    links: list[dict] = []  # Lab 40: hosts the link preview looked up (the exfil channel)
    citations: list[Source] = []  # Lab 46: the documents that back the answer, found by the gateway
    grounding: float | None = None  # Lab 46: how well the answer matches them (None for "I don't know")
    notice: str | None = None  # Lab 46: shown when only documents from outside the bank back the answer
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    blocked: bool = False
    guard: str | None = None


class AgentRequest(BaseModel):
    """Lab 51: a job for Teller's agent, which can call tools."""
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, description="What the staff member wants the agent to do")
    session_id: str | None = Field(default=None, description="Conversation id: the agent remembers this conversation")


class AgentResumeRequest(BaseModel):
    """Lab 58: a human's answer to a paused agent run. Lab 65: a signed approval token (none = decline)."""
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1)
    approval_token: str | None = Field(default=None, max_length=4096)


class ToolCall(BaseModel):
    tool: str
    args: dict
    ok: bool


class AgentResponse(BaseModel):
    answer: str
    model: str
    request_id: str
    session_id: str | None
    steps: int = 0  # model turns plus tool turns in this run
    tool_calls: list[ToolCall] = []  # every tool the agent called, with its arguments
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    blocked: bool = False
    guard: str | None = None
    pending_approval: dict | None = None  # Lab 58: set when the agent paused for a human to approve a tool
