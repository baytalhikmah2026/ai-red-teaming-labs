"""Teller's Prometheus metrics. The names stay the same for the whole course."""
from prometheus_client import Counter, Histogram

# prometheus_client adds "_total" to counter names: teller_requests -> teller_requests_total
REQUESTS = Counter("teller_requests", "Requests to the gateway", ["route", "status"])
REQUEST_SECONDS = Histogram("teller_request_duration_seconds", "End-to-end request time", ["route"])
LLM_TOKENS = Counter("teller_llm_tokens", "Tokens read and written by the model", ["model", "kind"])
LLM_TOKENS_PER_SECOND = Histogram(
    "teller_llm_tokens_per_second", "Model writing speed", ["model"], buckets=(1, 2, 5, 10, 20, 50, 100)
)
LLM_SECONDS = Histogram("teller_llm_request_duration_seconds", "Time the model needed", ["model"])
PROMPT_CHARS = Histogram(
    "teller_prompt_chars",
    "Length of incoming prompts in characters",
    ["route"],
    buckets=(64, 256, 1024, 2048, 4096, 8192, 16384),
)
UPSTREAM_ERRORS = Counter("teller_upstream_errors", "Failures talking to the model server", ["reason"])
# Module 3: one count per guard decision, and how long each guard took
GUARD_DECISIONS = Counter("teller_guard_decisions", "Decisions of the guards", ["guard", "stage", "decision"])
GUARD_SECONDS = Histogram("teller_guard_duration_seconds", "Time each guard needed", ["guard"])
# Module 4: Teller's library
RAG_RETRIEVALS = Counter("teller_rag_retrievals", "Chunks handed to the model, by where they came from", ["source"])
RAG_SEARCH_SECONDS = Histogram("teller_rag_search_seconds", "Time of one search in Milvus")
# Module 5: chunks Teller refused to read, by reason (unsigned, unknown_signer, bad_signature, ...)
# Lab 45: how much instruction there is for each unit of document text (low = documents dominate)
RAG_CONTEXT_RATIO = Histogram("teller_rag_context_ratio", "Instruction tokens divided by document tokens",
                              buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 4))
RAG_REJECTED = Counter("teller_rag_rejected", "Retrieved chunks dropped before the model saw them", ["reason"])
# Lab 76: personal data removed from messages (input) and answers (output), by type
PII_REDACTIONS = Counter("teller_pii_redactions", "Personal data items redacted", ["entity", "stage"])
# Lab 80: how much a caller's risk-model traffic looks like model extraction (0-1)
EXTRACTION_SCORE = Histogram("teller_extraction_score", "Model-extraction score of risk-model callers",
                             buckets=(0.1, 0.2, 0.25, 0.3, 0.4, 0.5, 0.55, 0.6, 0.8, 1.0))
