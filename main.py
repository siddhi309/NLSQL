"""FastAPI app for the Vanna-based clinic NL2SQL assignment."""

from __future__ import annotations

import asyncio
import json
import sqlite3
import time
import uuid
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from vanna.core.tool import ToolContext
from vanna.core.user import RequestContext, User

from query_templates import resolve_sql_from_templates
from sql_validation import validate_sql
from vanna_setup import DB_PATH, create_agent_bundle, preload_seed_memory


class ChatRequestBody(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)


class ChatResponseBody(BaseModel):
    message: str
    sql_query: str
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    chart: dict[str, Any] | None = None
    chart_type: str | None = None
    cached: bool = False


class HealthResponse(BaseModel):
    status: str
    database: str
    agent_memory_items: int
    llm_provider: str
    llm_mode: str


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
SAMPLE_QUESTIONS = [
    "How many patients do we have?",
    "List all doctors and their specializations",
    "Show me appointments for last month",
    "Which doctor has the most appointments?",
    "What is the total revenue?",
    "Show revenue by doctor",
    "How many cancelled appointments last quarter?",
    "Top 5 patients by spending",
    "Average treatment cost by specialization",
    "Show monthly appointment count for the past 6 months",
    "Which city has the most patients?",
    "List patients who visited more than 3 times",
    "Show unpaid invoices",
    "What percentage of appointments are no-shows?",
    "Show the busiest day of the week for appointments",
    "Revenue trend by month",
    "Average appointment duration by doctor",
    "List patients with overdue invoices",
    "Compare revenue between departments",
    "Show patient registration trend by month",
]

CACHE_TTL_SECONDS = 300
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = 30

bundle = create_agent_bundle()
query_cache: dict[str, tuple[float, dict[str, Any]]] = {}
rate_limits: dict[str, list[float]] = defaultdict(list)
seeded_memory_items = 0

app = FastAPI(
    title="Clinic NL2SQL API",
    description="Natural language to SQL chatbot using Vanna 2.0 and FastAPI",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.on_event("startup")
async def startup() -> None:
    global seeded_memory_items
    seeded_memory_items = await preload_seed_memory(bundle.memory)


def _request_context_from_fastapi(request: Request) -> RequestContext:
    return RequestContext(
        cookies=dict(request.cookies),
        headers=dict(request.headers),
        remote_addr=request.client.host if request.client else None,
        query_params=dict(request.query_params),
        metadata={},
    )


def _check_rate_limit(ip: str) -> None:
    now = time.time()
    entries = [ts for ts in rate_limits[ip] if now - ts <= RATE_LIMIT_WINDOW_SECONDS]
    if len(entries) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait a moment and try again.",
        )
    entries.append(now)
    rate_limits[ip] = entries


def _normalize_question(question: str) -> str:
    return " ".join(question.lower().split())


def _serialize_cell(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return str(value)
    return value


def _dataframe_to_rows(df: pd.DataFrame) -> list[list[Any]]:
    safe_df = df.where(pd.notnull(df), None)
    rows: list[list[Any]] = []
    for row in safe_df.itertuples(index=False, name=None):
        rows.append([_serialize_cell(v) for v in row])
    return rows


def _build_chart(df: pd.DataFrame, question: str) -> tuple[dict[str, Any] | None, str | None]:
    if df.empty or len(df.columns) < 2:
        return None, None

    x_col = df.columns[0]
    candidate_numeric = [c for c in df.columns[1:] if pd.api.types.is_numeric_dtype(df[c])]
    if not candidate_numeric:
        return None, None

    y_col = candidate_numeric[0]
    question_lower = question.lower()
    chart_type = "bar"

    if any(k in question_lower for k in ("trend", "monthly", "month", "over time")):
        chart_type = "line"
        fig = px.line(df, x=x_col, y=y_col, markers=True, title=f"{y_col} by {x_col}")
    elif "percentage" in question_lower:
        chart_type = "pie"
        fig = px.pie(df, names=x_col, values=y_col, title=f"{y_col} distribution")
    else:
        fig = px.bar(df, x=x_col, y=y_col, title=f"{y_col} by {x_col}", text_auto=True)

    fig.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=50, b=20))
    serialized = json.loads(json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder))
    return serialized, chart_type


def _build_summary(question: str, row_count: int) -> str:
    if row_count == 0:
        return "No data found for your question."
    if row_count == 1:
        return f"I found 1 result for: {question}"
    return f"I found {row_count} rows for: {question}"


def _execute_sql(sql: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


async def _search_memory_sql(question: str) -> str | None:
    seed_user = User(id="resolver", email="resolver@local", group_memberships=["admin"])
    context = ToolContext(
        user=seed_user,
        conversation_id="memory-lookup",
        request_id=f"memory-{uuid.uuid4().hex[:10]}",
        agent_memory=bundle.memory,
    )
    results = await bundle.memory.search_similar_usage(
        question=question,
        context=context,
        limit=1,
        similarity_threshold=0.62,
        tool_name_filter="run_sql",
    )
    if not results:
        return None
    sql = results[0].memory.args.get("sql")
    return str(sql).strip() if sql else None


async def _ask_vanna_for_sql(question: str, request_context: RequestContext) -> str | None:
    conversation_id = f"conv-{uuid.uuid4().hex[:12]}"
    try:
        async def _invoke() -> None:
            async for _ in bundle.agent.send_message(
                request_context=request_context,
                message=question,
                conversation_id=conversation_id,
            ):
                pass

        await asyncio.wait_for(_invoke(), timeout=20)
        return bundle.sql_runner.get_sql_for_conversation(conversation_id)
    except Exception:
        return None


async def _resolve_sql(question: str, request_context: RequestContext) -> str | None:
    sql = resolve_sql_from_templates(question)
    if sql:
        return sql

    sql = await _search_memory_sql(question)
    if sql:
        return sql

    if bundle.llm_ready:
        return await _ask_vanna_for_sql(question, request_context)
    return None


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/sample-questions")
async def sample_questions() -> dict[str, Any]:
    return {"questions": SAMPLE_QUESTIONS}


@app.post("/chat", response_model=ChatResponseBody)
async def chat(body: ChatRequestBody, request: Request) -> ChatResponseBody:
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question must not be empty.")
    if len(question) > 500:
        raise HTTPException(status_code=422, detail="Question is too long (max 500).")

    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    question_key = _normalize_question(question)
    cached = query_cache.get(question_key)
    now = time.time()
    if cached and (now - cached[0] <= CACHE_TTL_SECONDS):
        payload = dict(cached[1])
        payload["cached"] = True
        return ChatResponseBody(**payload)

    request_context = _request_context_from_fastapi(request)
    sql = await _resolve_sql(question, request_context)
    if not sql:
        raise HTTPException(
            status_code=400,
            detail="Could not generate SQL for this question. Try rephrasing it.",
        )

    is_valid, error = validate_sql(sql)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"SQL validation failed: {error}")

    try:
        df = _execute_sql(sql)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database query failed: {exc}") from exc

    columns = [str(c) for c in df.columns.tolist()]
    rows = _dataframe_to_rows(df)
    row_count = len(rows)
    chart, chart_type = _build_chart(df, question)
    message = _build_summary(question, row_count)

    payload = {
        "message": message,
        "sql_query": sql,
        "columns": columns,
        "rows": rows,
        "row_count": row_count,
        "chart": chart,
        "chart_type": chart_type,
        "cached": False,
    }
    query_cache[question_key] = (now, payload)
    return ChatResponseBody(**payload)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    db_status = "connected"
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("SELECT 1")
        conn.close()
    except Exception:
        db_status = "disconnected"

    user = User(id="health", email="health@local", group_memberships=["admin"])
    context = ToolContext(
        user=user,
        conversation_id="health",
        request_id=f"health-{uuid.uuid4().hex[:8]}",
        agent_memory=bundle.memory,
    )
    memories = await bundle.memory.get_recent_memories(context=context, limit=20000)
    memory_count = len(memories)

    llm_mode = "live" if bundle.llm_ready else "deterministic-fallback"
    return HealthResponse(
        status="ok",
        database=db_status,
        agent_memory_items=memory_count if memory_count else seeded_memory_items,
        llm_provider=bundle.provider,
        llm_mode=llm_mode,
    )
