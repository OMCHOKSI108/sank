"""Context memory ingestion and RAG query orchestration."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace import Workspace
from app.db.models.workspace_member import WorkspaceMember
from app.integrations.discord.bot_client import DiscordBotClient
from app.repositories import discord_guild_repository, memory_repository
from app.schemas.memory import DiscordIngestResponse, MemoryHitResponse, MemoryQueryResponse
from app.services.memory.ai_clients import embed_texts, generate_chat_reply
from app.services.memory.chunking import chunk_text
from service_constants import DISCORD_PROVIDER, MEMORY_DEFAULT_TOP_K

_SYSTEM_PROMPT = (
    "You are Sank, a concise workspace memory assistant. Answer ONLY from the provided "
    "context snippets. If the answer is not in the context, say so clearly in one sentence. "
    "Cite snippet numbers like [1] when used."
)


def resolve_member_in_workspace(db: Session, workspace_id: UUID, member_user_id: UUID) -> None:
    membership = db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == member_user_id,
        )
    ).scalar_one_or_none()
    if membership is None:
        raise AuthServiceError("User is not a member of your workspace.", 403)


def find_user_by_discord_id(
    db: Session,
    *,
    workspace_id: UUID,
    discord_user_id: str,
) -> UUID | None:
    row = db.execute(
        select(UserIntegration.user_id).where(
            UserIntegration.workspace_id == workspace_id,
            UserIntegration.provider == DISCORD_PROVIDER,
            UserIntegration.provider_account_id == discord_user_id,
            UserIntegration.status == "connected",
        )
    ).scalar_one_or_none()
    return row


def list_member_memories(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    limit: int = 50,
):
    return memory_repository.list_by_owner(
        db, workspace_id=workspace_id, owner_user_id=owner_user_id, limit=limit
    )


async def query_memory(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    question: str,
    top_k: int = MEMORY_DEFAULT_TOP_K,
) -> MemoryQueryResponse:
    q_vec = (await embed_texts([question]))[0]
    matches = memory_repository.search_similar(
        db,
        workspace_id=workspace_id,
        owner_user_id=owner_user_id,
        query_embedding=q_vec,
        top_k=top_k,
    )
    if not matches:
        return MemoryQueryResponse(
            answer="No context memory found yet for this account.",
            hits=[],
        )
    hits = [
        MemoryHitResponse(
            id=item.id,
            source=item.source,
            external_id=item.external_id,
            channel_id=item.channel_id,
            content=item.content,
            score=round(score, 4),
        )
        for item, score in matches
    ]
    context_block = "\n\n".join(
        f"[{idx + 1}] ({hit.source}) {hit.content}" for idx, hit in enumerate(hits)
    )
    answer = await generate_chat_reply(
        _SYSTEM_PROMPT,
        f"Context:\n{context_block}\n\nQuestion: {question}",
    )
    return MemoryQueryResponse(answer=answer, hits=hits)


async def ingest_discord_channel(
    db: Session,
    *,
    workspace: Workspace,
    guild_id: str,
    channel_id: str,
    limit: int = 50,
) -> DiscordIngestResponse:
    guild = discord_guild_repository.get_active_by_workspace_and_guild(db, workspace.id, guild_id)
    if guild is None or channel_id not in (guild.allowed_channel_ids or []):
        raise AuthServiceError("Guild channel is not allowed for your workspace.", 403)

    messages = await DiscordBotClient().read_messages(channel_id, limit=limit)
    cursor_raw = (guild.sync_cursors or {}).get(channel_id)
    cursor_int = int(cursor_raw) if isinstance(cursor_raw, str) and cursor_raw.isdigit() else 0

    pending: list[tuple[UUID, str, int, str, dict[str, Any]]] = []
    skipped_unlinked = 0
    max_msg_id = cursor_int
    for msg in messages:
        msg_id = str(msg.get("id") or "")
        if not msg_id or (msg_id.isdigit() and int(msg_id) <= cursor_int):
            continue
        author = msg.get("author") or {}
        if author.get("bot"):
            continue
        owner_id = find_user_by_discord_id(
            db, workspace_id=workspace.id, discord_user_id=str(author.get("id") or "")
        )
        if owner_id is None:
            skipped_unlinked += 1
            continue
        content = str(msg.get("content") or "").strip()
        for idx, piece in enumerate(chunk_text(content)):
            pending.append(
                (
                    owner_id,
                    f"{msg_id}#{idx}",
                    idx,
                    piece,
                    {"author_discord_id": str(author.get("id")), "timestamp": msg.get("timestamp")},
                )
            )
        if msg_id.isdigit() and int(msg_id) > max_msg_id:
            max_msg_id = int(msg_id)

    stored = 0
    if pending:
        vectors = await embed_texts([row[3] for row in pending])
        for (owner_id, ext_id, idx, piece, meta), vec in zip(pending, vectors, strict=True):
            memory_repository.upsert_memory(
                db,
                workspace_id=workspace.id,
                owner_user_id=owner_id,
                source=DISCORD_PROVIDER,
                external_id=ext_id,
                guild_id=guild_id,
                channel_id=channel_id,
                content=piece,
                chunk_index=idx,
                extra_metadata=meta,
                embedding=vec,
            )
            stored += 1

    last_id = str(max_msg_id) if max_msg_id > 0 else None
    if last_id and last_id != cursor_raw:
        cursors = dict(guild.sync_cursors or {})
        cursors[channel_id] = last_id
        guild.sync_cursors = cursors
    db.commit()
    return DiscordIngestResponse(
        guild_id=guild_id,
        channel_id=channel_id,
        messages_scanned=len(messages),
        chunks_stored=stored,
        skipped_unlinked_authors=skipped_unlinked,
        last_message_id=last_id,
    )
