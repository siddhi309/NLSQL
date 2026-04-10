"""SQL safety validation utilities for the NL2SQL assignment."""

from __future__ import annotations

import re
from typing import Tuple


DISALLOWED_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "EXEC",
    "EXECUTE",
    "XP_",
    "SP_",
    "GRANT",
    "REVOKE",
    "SHUTDOWN",
    "ATTACH",
    "DETACH",
    "VACUUM",
}

SYSTEM_TABLE_PATTERNS = (
    r"\bsqlite_master\b",
    r"\bsqlite_schema\b",
    r"\bsqlite_temp_master\b",
    r"\bpragma\b",
)


def _strip_sql_comments(sql: str) -> str:
    without_line = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)
    without_block = re.sub(r"/\*.*?\*/", "", without_line, flags=re.DOTALL)
    return without_block.strip()


def validate_sql(sql: str) -> Tuple[bool, str]:
    """Validate that SQL is read-only and safe for this assignment."""
    if not sql or not sql.strip():
        return False, "Generated SQL is empty."

    cleaned = _strip_sql_comments(sql)
    upper_sql = cleaned.upper()

    if ";" in cleaned.strip()[:-1]:
        return False, "Only one SQL statement is allowed."

    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        return False, "Only SELECT queries are allowed."

    for keyword in DISALLOWED_KEYWORDS:
        # Keep word boundary matching, but allow prefix checks for xp_/sp_.
        if keyword.endswith("_"):
            if keyword in upper_sql:
                return False, f"Dangerous keyword blocked: {keyword}"
        else:
            if re.search(rf"\b{re.escape(keyword)}\b", upper_sql):
                return False, f"Dangerous keyword blocked: {keyword}"

    for pattern in SYSTEM_TABLE_PATTERNS:
        if re.search(pattern, cleaned, flags=re.IGNORECASE):
            return False, "System table access is not allowed."

    return True, ""

