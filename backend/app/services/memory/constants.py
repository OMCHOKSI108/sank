"""Memory/RAG constants and OpenAI-compatible base URL normalization."""

CHUNK_MAX_CHARS = 1200
CHUNK_OVERLAP_CHARS = 150
DISCORD_GROUP_WINDOW_SECONDS = 300
DEFAULT_TOP_K = 6
MAX_TOP_K = 25
MIN_SIMILARITY_THRESHOLD = 0.05
LIVE_FETCH_DEFAULT_LIMIT = 15
BACKOFF_BASE_SECONDS = 0.5
BACKOFF_MAX_SECONDS = 8.0
ROUTER_MAX_TOKENS = 400
CHAT_MAX_TOKENS = 600
DISCORD_REPLY_MAX_CHARS = 1900


def normalize_openai_base_url(url: str) -> str:
    """Strip trailing slashes and collapse duplicate /v1 suffixes."""
    cleaned = url.strip().rstrip("/")
    while cleaned.endswith("/v1/v1"):
        cleaned = cleaned[:-3]
    if not cleaned.endswith("/v1"):
        cleaned = f"{cleaned}/v1"
    return cleaned
