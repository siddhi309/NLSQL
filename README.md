# Clinic NL2SQL Assignment (Vanna 2.0 + FastAPI)

This project implements the complete internship assignment pipeline:

- Natural language question -> SQL
- SQL safety validation (SELECT-only)
- SQLite execution
- Result table + Plotly chart + natural-language summary
- FastAPI backend + attractive web UI (glassmorphism + neumorphism + smooth animations)

## LLM Choice

Primary provider: **Google Gemini (`gemini-2.5-flash`)**

If `GOOGLE_API_KEY` is not configured, the app automatically uses a deterministic fallback path (seeded memory + template matching) so the assignment still runs end-to-end.

## Project Structure

```text
project/
  setup_database.py
  seed_memory.py
  vanna_setup.py
  main.py
  query_templates.py
  sql_validation.py
  requirements.txt
  README.md
  RESULTS.md
  clinic.db                # generated
  seed_memory.json         # generated
  static/
    index.html
    styles.css
    app.js
```

## Setup Instructions

1. Open terminal in `project/`.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Add `.env` (optional but recommended for live LLM mode):

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your-google-key
GOOGLE_MODEL=gemini-2.5-flash
```

Alternative providers:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your-groq-key
GROQ_MODEL=llama-3.3-70b-versatile
```

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3
OLLAMA_BASE_URL=http://localhost:11434/v1
```

4. Create database + dummy data:

```bash
python setup_database.py
```

5. Seed memory with Q&A SQL pairs:

```bash
python seed_memory.py
```

6. Run API server:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

7. Open UI:
- `http://127.0.0.1:8000`

## Assignment Required Run Command

```bash
pip install -r requirements.txt && python setup_database.py && python seed_memory.py && uvicorn main:app --port 8000
```

## API Documentation

### `POST /chat`

Request:

```json
{ "question": "Show me the top 5 patients by total spending" }
```

Response shape:

```json
{
  "message": "I found 5 rows for: Top 5 patients by spending",
  "sql_query": "SELECT ...",
  "columns": ["first_name", "last_name", "total_spending"],
  "rows": [["Ananya", "Patel", 15894.2]],
  "row_count": 5,
  "chart": { "data": [], "layout": {} },
  "chart_type": "bar",
  "cached": false
}
```

### `GET /health`

```json
{
  "status": "ok",
  "database": "connected",
  "agent_memory_items": 20,
  "llm_provider": "gemini",
  "llm_mode": "live or deterministic-fallback"
}
```

## Architecture Overview

1. `main.py` receives user question.
2. SQL is resolved using:
   - deterministic templates (required 20 questions),
   - seeded Vanna memory similarity,
   - optional live Vanna agent with selected LLM.
3. SQL passes strict validation (`sql_validation.py`).
4. Query executes on `clinic.db`.
5. API returns message + SQL + rows + chart.
6. Frontend renders chat cards and Plotly graph with animated UI.

## Bonus Features Implemented

- Plotly chart generation
- Input validation
- Query caching
- Basic rate limiting
- Structured response handling and friendly errors
- Premium animated frontend design (glassmorphism + neumorphism)

