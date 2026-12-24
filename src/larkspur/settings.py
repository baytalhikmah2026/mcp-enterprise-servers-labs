"""The data room's settings, read from environment variables that start with LARKSPUR_.

Values come from, in this order (a later source wins):
  1. the defaults below
  2. .env in the project folder (optional, never committed)
  3. ~/.config/larkspur/larkspur.env (secrets, outside the repository)
  4. ~/.config/larkspur/vault.env (the way into the vault, new every day)
  5. real environment variables

Show the current settings:  uv run python -m larkspur.settings
"""
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SECRETS_FILE = Path.home() / ".config" / "larkspur" / "larkspur.env"
VAULT_FILE = SECRETS_FILE.with_name("vault.env")


def comma_list(text: str) -> list[str]:
    """"a, b" -> ["a", "b"], and an empty text -> an empty list."""
    return [part.strip() for part in text.split(",") if part.strip()]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LARKSPUR_",
        env_file=(".env", SECRETS_FILE, VAULT_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    dataroom_dir: Path = Path("dataroom")
    notes_key: SecretStr = SecretStr("")
    notes_key_old: SecretStr = SecretStr("")  # Lab 28: the key before, until every note has moved
    # Lab 4: the local AI model
    ollama_host: str = "http://127.0.0.1:11434"
    chat_model: str = "llama3.2:3b"
    embed_model: str = "nomic-embed-text:v1.5"
    # Lab 8: tools
    max_doc_chars: int = 6000
    notes_dir: Path = Path("var/notes")
    # Lab 9: the agent (and since Lab 11, the longest answer it may write, in tokens)
    agent_max_tokens: int = 400
    agent_max_steps: int = 6
    # Lab 14: long jobs, and the tools the agent offers its model
    index_pause_seconds: float = 1.0
    job_ttl_seconds: float = 900
    agent_tools: str = (  # Lab 65: full names, so nobody else's tool can slip in under the same name
        "dataroom__list_documents,dataroom__read_document,dataroom__document_stats_v2,dataroom__key_figures"
        ",dataroom__search_documents,finance__batch_report,finance__customer_deliveries"
        ",graph__suppliers_of,graph__what_depends_on"
        ",ip-library__search_by_meaning,blobs__list_files,plant-stream__plant_events"
        ",memory__list_memories,memory__recall"  # Lab 64: reading only; saving is a task of its own
    )
    # Lab 15: how often to look for changed documents (0 = never)
    watch_seconds: float = 2.0
    # Lab 16: how many search hits fit on one page
    page_size: int = 5
    # Lab 17: how long the agent waits for one tool, in seconds
    tool_timeout_seconds: float = 30.0
    # Lab 19: how much the server logs (debug, info, warning or error)
    log_level: str = "info"
    # Lab 21: the data room's network address, and who may call it (lists are separated by commas)
    http_host: str = "127.0.0.1"
    http_port: int = 8101
    allowed_hosts: str = "localhost:8101,127.0.0.1:8101"
    allowed_origins: str = ""
    # Lab 22: mutual TLS: the folder with the certificates, and whose certificate each side shows
    certs_dir: Path = Path("infra/certs/out")
    server_cert: str = "dataroom"
    server_tls: bool = True  # Lab 55: only off where a mesh encrypts the line and checks the caller
    metrics_port: int = 0  # Lab 56: a door of its own for the numbers; 0 means there is none
    client_cert: str = "agent"
    # Lab 23: the list of certificates that no longer count ("" = don't check)
    revocation_list: str = "ca.crl"
    # Lab 24: tokens: the address they must be made for, who signs them, and how the agent signs in
    public_url: str = "https://localhost:8101/mcp"
    issuer_url: str = "http://localhost:8180/realms/orrinmoor"
    agent_client_id: str = "larkspur-agent"
    agent_secret: SecretStr = SecretStr("")
    agent_scopes: str = "dataroom:read"
    # Lab 25: sign in as a person, and what the data room needs to ask the partner on that person's behalf
    login: bool = False
    login_key: SecretStr = SecretStr("")
    server_client_id: str = "larkspur-dataroom"
    server_secret: SecretStr = SecretStr("")
    partner_url: str = "http://localhost:8190"
    # Lab 26: how many requests a caller may send at once, and how fast new ones are allowed ("" = no limit)
    valkey_url: str = "redis://localhost:6379"
    rate_burst: int = 20
    rate_per_second: float = 5
    # Lab 29: where the server itself reaches Keycloak and the partner, if not at the addresses above
    keycloak_address: str = ""
    partner_address: str = ""
    # Lab 31: the finance database
    postgres_url: str = "postgresql://localhost:5432/larkspur"
    # Lab 32: the vault that makes the logins for it. scripts/vault_setup.sh writes the last two.
    vault_address: str = "http://localhost:8200"
    vault_role_id: str = ""
    vault_secret_id: SecretStr = SecretStr("")
    vault_token_file: Path | None = None  # Lab 57: in the cluster, a pass from Kubernetes takes the place of these two
    # Lab 33: whose rows you see over stdio, where nobody signs in: quillon, halvenwick or advisor ("" = none)
    side: str = ""
    # Lab 34: the research library, searched by meaning
    vector_store: Literal["milvus", "pinecone"] = "milvus"
    milvus_url: str = "http://localhost:19530"
    pinecone_host: str = "http://localhost:5081"  # the practice server
    pinecone_api_key: SecretStr = SecretStr("practice-only")
    min_score: float = 0.6  # passages below this are about something else
    # Lab 35: the deal's files
    s3_url: str = "http://localhost:8333"
    s3_bucket: str = "deal-files"
    s3_key_id: str = "reader"
    s3_secret: SecretStr = SecretStr("")
    max_part_bytes: int = 4_000  # of a text, for the model
    max_file_bytes: int = 2_000_000  # of a whole file, for a person's program
    # Lab 36: the supply chain
    neo4j_url: str = "bolt://localhost:7687"
    neo4j_password: SecretStr = SecretStr("")
    # Lab 37: news from the plants
    kafka_address: str = "localhost:9092"
    plant_news_seconds: float = 1.0  # tell subscribers at most this often
    # Lab 39: answers we keep for a while ("" = keep nothing)
    cache_url: str = "redis://localhost:6380"
    # Lab 40: the front door: its secret, where the servers behind it are, and how long it waits for each
    gateway_secret: SecretStr = SecretStr("")
    lake_url: str = "https://localhost:{port}/mcp"
    lake_seconds: float = 15
    # Lab 41: the caller's context: is the WAF in front of us, which computers may call, and how often in a minute
    behind_waf: bool = False
    known_computers: str = "agent"
    calls_per_minute: int = 120
    # Lab 42: the tables of the rules, and your own roles over stdio, where nobody signs in ("" = none)
    policies_dir: Path = Path("policies")
    roles: str = ""
    # Lab 43: what you need things for, sent with every call; and, over stdio, what you are cleared for
    purpose: str = ""
    purposes: str = ""
    # Lab 44: the judge, and how long we wait for an answer before it counts as a no
    opa_url: str = "http://127.0.0.1:8181"
    opa_seconds: float = 0.5
    # Lab 45: where the logbooks are
    audit_dir: Path = Path("var/audit")
    # Lab 47: the register of uses, and the seals of the logbooks
    compliance_dir: Path = Path("compliance")
    # Lab 49: which addresses belong to which country
    regions_file: Path = Path("infra/regions/addresses.csv")
    # Lab 61: the servers that the lead works with, and how long we wait until all of them are there
    catalog_servers: str = "larkspur-dataroom,larkspur-finance,larkspur-graph,larkspur-memory"
    catalog_seconds: float = 60
    # Lab 63: below this score, a question is for nobody; closer together than this, two servers are asked
    route_min_score: float = 0.55
    route_margin: float = 0.02
    # Lab 64: the memory server's way into the vault (scripts/vault_setup.sh writes it), and how long things are kept
    memory_role_id: str = ""
    memory_secret_id: SecretStr = SecretStr("")
    memory_run_hours: float = 24
    memory_long_days: float = 30
    # Lab 66: what we send to the two companies, and the key that seals an open question while a person thinks about it
    outbox_dir: Path = Path("var/outbox")
    state_key: SecretStr = SecretStr("")
    answer_minutes: float = 10
    # Lab 67: the numbers desk, an agent of its own, and how long the lead waits for it
    numbers_desk_secret: SecretStr = SecretStr("")
    desk_seconds: float = 120
    # Lab 68: the planner's team, and how many plans it may write for one question
    plan_servers: str = "larkspur-finance,larkspur-graph"
    plan_tries: int = 3
    # Lab 69: whom our servers may ring when a job is done, and the secret we share with the deal desk
    receivers_file: Path = Path("infra/webhooks/receivers.toml")
    deal_desk_secret: SecretStr = SecretStr("")
    # Lab 70: the analyst's team, and where its reports lie
    analyst_servers: str = "larkspur-finance,larkspur-graph,larkspur-blobs,larkspur-memory"
    reports_dir: Path = Path("var/reports")
    # Lab 97: the team for the final question: three over the network, three on this computer
    merger_servers: str = (
        "larkspur-finance-http,larkspur-ip-library-http,larkspur-market-wire-http,"
        "larkspur-contracts,larkspur-blobs,larkspur-dataroom"
    )
    # Lab 73: the sealed desk, and the file with its pass (None = we have no pass to show)
    sealed_desk_secret: SecretStr = SecretStr("")
    pass_file: Path | None = None
    # Lab 76: how many of us may talk to one server behind the front door at once, and how long the next one waits
    lake_places: int = 10
    lake_wait_seconds: float = 2
    # Lab 81: the price vendor, our key for it, the companies we compare with, and when a price is too old
    market_url: str = "http://localhost:8192"
    market_key: SecretStr = SecretStr("")
    market_peers: str = "OSTM,KSTH,BRML,VNTO"
    market_seconds: float = 30
    market_stale_minutes: float = 20
    # Lab 82: the hospital's server with the study data
    fhir_url: str = "http://localhost:8090/fhir"
    # Lab 84: the store for the security logs
    loki_url: str = "http://localhost:3100"
    # Lab 85: the inventory server's way into the vault (scripts/vault_setup.sh writes it)
    inventory_role_id: str = ""
    inventory_secret_id: SecretStr = SecretStr("")
    # Lab 86: the controller of hall 2 (a pretend one!), and how long we wait for its answer
    plc_host: str = "127.0.0.1"
    plc_port: int = 5020
    plc_seconds: float = 3
    # Lab 87: the keeper's diary, how many seconds go into one summary, where the office is, and how long the line is
    edge_diary: Path = Path("var/edge/diary.db")
    edge_every: int = 60
    office_url: str = "https://office:9443"
    line_ms: int = 45
    # Lab 89: really ask arXiv? Otherwise, we read the saved example
    research_live: bool = False
    # Lab 91: the region where this server stands. Papers with a region in their label open only there
    home_region: str = "eu"
    # Lab 92: the copy of the finance database in the US ("" = there is none), and the age at which it's no use any more
    postgres_copy_url: str = ""
    copy_oldest_minutes: float = 60


if __name__ == "__main__":
    settings = Settings()
    for name, value in settings.model_dump().items():
        print(f"{name:<20} {value!r}")
