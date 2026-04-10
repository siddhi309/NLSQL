"""Vanna 2.0 setup for the clinic NL2SQL assignment."""

from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from vanna import Agent
from vanna.capabilities.sql_runner import RunSqlToolArgs, SqlRunner
from vanna.core.registry import ToolRegistry
from vanna.core.tool import ToolContext
from vanna.core.user import RequestContext, User, UserResolver
from vanna.integrations.local.agent_memory import DemoAgentMemory
from vanna.integrations.mock import MockLlmService
from vanna.integrations.sqlite import SqliteRunner
from vanna.tools import RunSqlTool, VisualizeDataTool
from vanna.tools.agent_memory import (
    SaveQuestionToolArgsTool,
    SearchSavedCorrectToolUsesTool,
)

from sql_validation import validate_sql


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "clinic.db"
SEED_FILE = BASE_DIR / "seed_memory.json"


class DefaultUserResolver(UserResolver):
    """Resolve every request as a default user with user/admin access groups."""

    async def resolve_user(self, request_context: RequestContext) -> User:
        email = request_context.get_header("x-user-email") or "default@local"
        return User(id=email, email=email, group_memberships=["user", "admin"])


class TrackingValidatingSqliteRunner(SqlRunner):
    """Wrap SqliteRunner with SQL validation and executed-SQL tracking."""

    def __init__(self, database_path: str):
        self._runner = SqliteRunner(database_path)
        self._sql_by_conversation: dict[str, str] = {}
        self._last_sql: str | None = None

    async def run_sql(self, args: RunSqlToolArgs, context: ToolContext):
        is_valid, err = validate_sql(args.sql)
        if not is_valid:
            raise ValueError(f"SQL validation failed: {err}")

        sql = args.sql.strip()
        self._last_sql = sql
        self._sql_by_conversation[context.conversation_id] = sql
        return await self._runner.run_sql(args, context)

    def get_sql_for_conversation(self, conversation_id: str) -> str | None:
        return self._sql_by_conversation.get(conversation_id)

    def get_last_sql(self) -> str | None:
        return self._last_sql


@dataclass
class AgentBundle:
    agent: Agent
    memory: DemoAgentMemory
    sql_runner: TrackingValidatingSqliteRunner
    provider: str
    llm_ready: bool
    llm_note: str


def _build_llm(provider: str):
    provider = provider.lower().strip()
    if provider == "gemini":
        from vanna.integrations.google import GeminiLlmService

        api_key = os.getenv("GOOGLE_API_KEY")
        model = os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")
        if not api_key:
            return (
                MockLlmService(
                    "GOOGLE_API_KEY missing. Running deterministic template/memory mode."
                ),
                False,
                "Gemini key missing; fallback to deterministic mode.",
            )
        return (GeminiLlmService(model=model, api_key=api_key, temperature=0.0), True, "Gemini ready")

    if provider == "groq":
        from vanna.integrations.openai import OpenAILlmService

        api_key = os.getenv("GROQ_API_KEY")
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        if not api_key:
            return (
                MockLlmService(
                    "GROQ_API_KEY missing. Running deterministic template/memory mode."
                ),
                False,
                "Groq key missing; fallback to deterministic mode.",
            )
        return (
            OpenAILlmService(
                model=model,
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1",
            ),
            True,
            "Groq ready",
        )

    if provider == "ollama":
        from vanna.integrations.openai import OpenAILlmService

        model = os.getenv("OLLAMA_MODEL", "llama3")
        return (
            OpenAILlmService(
                model=model,
                api_key="ollama",
                base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
            ),
            True,
            "Ollama configured (ensure local Ollama server is running).",
        )

    raise ValueError("Unsupported provider. Use one of: gemini, groq, ollama")


def _build_tool_registry(sql_runner: TrackingValidatingSqliteRunner) -> ToolRegistry:
    tools = ToolRegistry()
    tools.register_local_tool(RunSqlTool(sql_runner=sql_runner), access_groups=["user", "admin"])
    tools.register_local_tool(VisualizeDataTool(), access_groups=["user", "admin"])
    tools.register_local_tool(SaveQuestionToolArgsTool(), access_groups=["admin"])
    tools.register_local_tool(
        SearchSavedCorrectToolUsesTool(),
        access_groups=["user", "admin"],
    )
    return tools


def create_agent_bundle() -> AgentBundle:
    """Create Vanna agent bundle used by FastAPI and seeding scripts."""
    load_dotenv()
    provider = os.getenv("LLM_PROVIDER", "gemini")

    llm_service, llm_ready, llm_note = _build_llm(provider)
    memory = DemoAgentMemory(max_items=10000)
    sql_runner = TrackingValidatingSqliteRunner(str(DB_PATH))
    tools = _build_tool_registry(sql_runner)
    user_resolver = DefaultUserResolver()

    agent = Agent(
        llm_service=llm_service,
        tool_registry=tools,
        user_resolver=user_resolver,
        agent_memory=memory,
    )
    return AgentBundle(
        agent=agent,
        memory=memory,
        sql_runner=sql_runner,
        provider=provider,
        llm_ready=llm_ready,
        llm_note=llm_note,
    )


async def preload_seed_memory(memory: DemoAgentMemory, seed_file: Path = SEED_FILE) -> int:
    """Load seed Q&A SQL pairs from JSON and store in DemoAgentMemory."""
    if not seed_file.exists():
        return 0

    raw = json.loads(seed_file.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return 0

    user = User(id="seed-loader", email="seed@local", group_memberships=["admin"])
    inserted = 0
    for item in raw:
        question = str(item.get("question", "")).strip()
        sql = str(item.get("sql", "")).strip()
        if not question or not sql:
            continue
        valid, err = validate_sql(sql)
        if not valid:
            continue

        context = ToolContext(
            user=user,
            conversation_id="seed-loader-conversation",
            request_id=f"seed-load-{inserted}",
            agent_memory=memory,
            metadata={"seed_loader": True},
        )
        await memory.save_tool_usage(
            question=question,
            tool_name="run_sql",
            args={"sql": sql},
            context=context,
            success=True,
            metadata={"seeded": True},
        )
        inserted += 1
    return inserted


def preload_seed_memory_sync(memory: DemoAgentMemory, seed_file: Path = SEED_FILE) -> int:
    """Sync wrapper for preloading seed memory in non-async scripts."""
    return asyncio.run(preload_seed_memory(memory, seed_file))

