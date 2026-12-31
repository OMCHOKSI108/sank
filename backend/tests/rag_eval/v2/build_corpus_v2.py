"""Build a 2,400+ message threaded Discord & Google Chat corpus with hard phenomena."""

from __future__ import annotations

import json
import random
from datetime import UTC, datetime, timedelta

from tests.rag_eval.corpus_sources import CORPUS_SOURCES
from tests.rag_eval.fetch_corpus import DATA_DIR, _download, clean_document_text, split_into_passages
from tests.rag_eval.v2.corpus_extras import (
    AUTHORS_DC, AUTHORS_GC, ENVS, EXTRA_SOURCES, INDIRECT_INJECTIONS,
    PARAM_SPECS, SERVICES, SHORT_REPLIES, inject_typos,
)
from tests.rag_eval.v2.schemas_v2 import ThreadMessage

V2_DATA_DIR = DATA_DIR / "v2"
CORPUS_V2_PATH = V2_DATA_DIR / "corpus_v2.jsonl"
FACTS_V2_PATH = V2_DATA_DIR / "facts_v2.json"
MANIFEST_V2_PATH = V2_DATA_DIR / "manifest_v2.json"
_DC_CH = ("#data-pgvector", "#backend-auth", "#sec-reviews", "#dev-tooling", "#ml-local-llm", "#platform-infra", "#incident-ops")
_GC_SP = ("space/sre-platform", "space/db-migrations", "space/qa-engineering", "space/frontend-core", "space/architecture", "space/release-eng")


def _pick_meta(provider: str, rng: random.Random) -> tuple[str, str, str]:
    if provider == "discord":
        return "guild-sank-v2", rng.choice(_DC_CH), rng.choice(AUTHORS_DC)
    return "gchat-sank-v2", rng.choice(_GC_SP), rng.choice(AUTHORS_GC)
