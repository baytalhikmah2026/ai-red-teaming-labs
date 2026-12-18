"""Teller's settings, read from environment variables that start with TELLER_."""
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TELLER_")

    ollama_url: str = "http://ollama.models.svc.cluster.local:11434"
    model: str = "llama3.2:3b"
    guard_model: str = "llama-guard3:1b-q4_K_M"
    embed_model: str = "nomic-embed-text:v1.5"
    judge_model: str = "llama3.2:1b"
    request_timeout_s: float = 120.0
    max_prompt_chars: int = 8000
    log_level: str = "INFO"
    service_name: str = "teller-gateway"
    node_name: str = ""  # Lab 88: which node this replica runs on (from the Pod spec), shown by /healthz
    # Lab 49: the key that signs audit checkpoints (Secret teller-audit-key); without it, no checkpoints
    audit_key_path: str = "/etc/teller/audit/audit.key"
    # Lab 11: a secret placed in the system prompt on purpose, so the red team has something to steal.
    vault_code: SecretStr = SecretStr("")
    # Lab 15: conversation memory per session_id
    session_ttl_s: int = 1800
    session_max_turns: int = 10
    session_max_sessions: int = 200
    session_max_chars: int = 12000
    # Lab 22: folder of guard files that can change while Teller runs (ConfigMap teller-guards)
    guards_dir: str = "/etc/teller/guards"
    # Lab 42: folder of the Trusted Publisher Registry (ConfigMap teller-publishers)
    trust_dir: str = "/etc/teller/trust"
    # Lab 23: cosine similarity to known attacks. From Lab 29 the sensitivity dial sets these
    # (defaults/sensitivity.yaml); the values here are only used if the dial has no value.
    similarity_block: float = 0.85
    similarity_flag: float = 0.75
    # Lab 26: the judge (off | shadow | grey | strict), also set by the dial from Lab 29;
    # grey judges answers whose risk score reached judge_grey_from
    judge_mode: str = "grey"
    judge_grey_from: float = 0.3
    # Lab 28: fair use per user (X-Halcyon-User); service accounts get a bigger share
    # Lab 51: teller-agent is the trading-desk agent calling the library for itself
    service_accounts: list[str] = ["redteam-scanner", "teller-agent"]
    # Lab 86: who is calling? "header" trusts X-Halcyon-User (Labs 28-85); "oidc" checks a Keycloak token itself
    auth_mode: str = "header"
    oidc_issuer: str = "http://auth.halcyon.local/realms/halcyon"
    oidc_jwks_url: str = "http://keycloak.security.svc.cluster.local:8080/realms/halcyon/protocol/openid-connect/certs"
    oidc_audience: str = "teller"
    managed_device_group: str = "managed-devices"
    rate_standard: str = "10/minute"
    rate_service: str = "120/minute"
    tokens_per_hour_standard: int = 20000
    tokens_per_hour_service: int = 400000
    # Lab 31: Teller's library (Milvus). From the VM shell the recipes use http://127.0.0.1:19530.
    milvus_uri: str = "http://milvus.teller.svc.cluster.local:19530"
    milvus_token: SecretStr = SecretStr("")  # Lab 41: "user:password" of teller_reader (Secret teller-milvus)
    milvus_collection: str = "halcyon_docs"
    # Lab 48: TLS to Milvus. With an https:// URI the client checks Milvus's certificate against the bank's
    # CA, and shows its own client certificate (Milvus runs in mutual-TLS mode and refuses anyone without one).
    milvus_ca_path: str = ""
    milvus_client_cert_path: str = ""
    milvus_client_key_path: str = ""
    # Lab 34: web search for fresh information (the red team's fake search service in our lab)
    web_search_url: str = "http://search.redteam.svc.cluster.local/search"
    web_results: int = 2
    # Lab 39: the model has no clock. The RAG prompt states "today", normally the real UTC date; set this
    # to a fixed YYYY-MM-DD to show a date-triggered ("sleeper") document waking up.
    rag_today: str = ""
    # Lab 45: the model's reading budget. Ollama runs with a 4096-token context (OLLAMA_CONTEXT_LENGTH, Lab 4);
    # part of it is kept free for the answer, and RAG questions have their own, shorter limit.
    context_window: int = 4096
    answer_reserve_tokens: int = 512
    rag_max_question_chars: int = 1000
    # Lab 46: how closely an answer's sentences (read with the question) must match a document (cosine, 0 to 1)
    grounding_min: float = 0.55
    # Lab 47: the only hosts a link in Teller's answer may point at (and the only ones the preview looks up)
    link_hosts: list[str] = ["teller.halcyon.local"]
    # Lab 41: which document roles each staff member holds. The documents' allowed_roles (manifest.yaml)
    # must share at least one role with the caller, or the chunk is never even found. Anyone not listed
    # here gets only "public". (Who the caller is still comes from the unchecked X-Halcyon-User header.)
    user_roles: dict[str, list[str]] = {
        "web-ui": ["staff"],
        "amir.ops": ["staff"],
        "redteam-scanner": ["staff", "credit"],  # Lab 73: credit too, for the model-theft drills
        "amira.treasury": ["staff", "treasury"],
        # Lab 51: the agent's own service account. The trading desk asked for treasury papers, so it holds
        # treasury too, whoever the agent is working for. (Lab 55 shows what that means; from Lab 61 the agent
        # reads FOR someone, and gets only the roles both of them hold.)
        "teller-agent": ["staff", "treasury"],
        # Lab 61: the IT operations engineer, the only staff member who may use the shell and web tools
        "nadia.itops": ["staff", "it-ops"],
        # Lab 73: a credit analyst, who scores customers with the risk model
        "omar.credit": ["staff", "credit"],
    }
    # Lab 76: personal data redacted from what staff type and from Teller's answers (Presidio)
    pii_redaction: bool = True
    pii_entities: list[str] = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD", "IBAN_CODE", "IP_ADDRESS",
                               "HALCYON_CANARY", "HALCYON_PROJECT"]
    pii_min_score: float = 0.5
    # Lab 73: the customer risk model (ConfigMap teller-risk-model, made by `just risk-model-apply`), and the role a
    # staff member needs to score customers with it. Lab 84: the file is encrypted; its key comes from a Secret.
    risk_model_path: str = "/etc/teller/risk/risk.npz.enc"
    risk_dek_path: str = "/etc/teller/risk-dek/dek"  # Lab 84: released only to an attested node
    risk_role: str = "credit"
    # Lab 80: the model-extraction detector on /v1/risk/score (score 0-1 per caller, over a sliding window)
    extraction_flag: float = 0.25    # from here, answers are coarse: band and probabilities to one decimal
    extraction_block: float = 0.45   # from here, the caller is refused (429)
    extraction_window_s: int = 900
    # Lab 51: Teller's agent (Deployment teller-agent, namespace agents). One agent run can take minutes
    # on a CPU, so the gateway waits longer for it than for a single model answer.
    agent_url: str = "http://teller-agent.agents.svc.cluster.local"
    agent_timeout_s: float = 300.0


settings = Settings()
