"""Seed Vanna DemoAgentMemory with known-good NL question to SQL patterns."""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path

from vanna.core.tool import ToolContext
from vanna.core.user import User
from vanna.integrations.local.agent_memory import DemoAgentMemory

from query_templates import TEMPLATES
from sql_validation import validate_sql


SEED_FILE = Path(__file__).resolve().parent / "seed_memory.json"


def build_seed_pairs() -> list[dict[str, str]]:
    pairs: list[dict[str, str]] = []
    canonical_questions = [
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
    for question, template in zip(canonical_questions, TEMPLATES):
        pairs.append({"question": question, "sql": template.sql.strip()})
    return pairs


async def seed_demo_memory(pairs: list[dict[str, str]]) -> int:
    memory = DemoAgentMemory(max_items=2000)
    user = User(id="seed-user", email="seed@example.com", group_memberships=["admin"])

    inserted = 0
    for pair in pairs:
        is_valid, err = validate_sql(pair["sql"])
        if not is_valid:
            raise ValueError(f"Seed SQL failed validation for '{pair['question']}': {err}")

        context = ToolContext(
            user=user,
            conversation_id="seed-conversation",
            request_id=f"seed-{uuid.uuid4().hex[:12]}",
            agent_memory=memory,
        )
        await memory.save_tool_usage(
            question=pair["question"],
            tool_name="run_sql",
            args={"sql": pair["sql"]},
            context=context,
            success=True,
            metadata={"seeded": True},
        )
        inserted += 1
    return inserted


def main() -> None:
    pairs = build_seed_pairs()
    inserted = asyncio.run(seed_demo_memory(pairs))

    SEED_FILE.write_text(json.dumps(pairs, indent=2), encoding="utf-8")
    print(f"Seeded {inserted} question-SQL pairs and wrote {SEED_FILE.name}")


if __name__ == "__main__":
    main()

