"""What goes into Teller's API and what comes out."""
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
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
