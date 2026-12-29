# RepairDesk | Voice AI Agent

Shramii AI/ML Internship assignment · Sanskar Soni · B.Tech CSE (AI & ML), ABES Engineering College

A simulated repair-service call centre: 10 booked visits, 3 technicians and 4 waiting customers. No real calls, phone numbers or personal data. State and routing use LangGraph, extraction uses LangChain prompts and Pydantic structured output, and FAQ answers are retrieved from a fictional FAQ/price list. A human queue protects uncertain and urgent cases.

## Quick start (Windows / Linux / macOS)

Install Python 3.12. From the project root:

    python -m venv .venv
    # Windows PowerShell:
    .\.venv\Scripts\Activate.ps1
    # Linux/macOS: source .venv/bin/activate
    python -m pip install -r requirements.txt
    python main.py
    python -m pytest -q
    python -m streamlit run app.py

If activation is disabled on Windows, use .\.venv\Scripts\python.exe directly. The UI opens in the browser, with the batch simulation, editable customer reply, transcript, extracted JSON, FAQ citations, schedule and human queue.

**Offline mode** is the reproducible default. The model adapter is a deterministic mock callable in a LangChain chain, not a real LLM. It validates Pydantic JSON and handles the provided examples. **Gemini mode** uses an actual model and native structured output, then applies deterministic safety/slot validation. In both modes final booking decisions are programmatic. No model training or telephony is needed.

### Real LLM mode (optional, own authorized API key)

Copy .env.example to .env and set GOOGLE_API_KEY and GEMINI_MODEL to an available model in your Google AI Studio project (default gemini-3.5-flash-lite). Confirm free quota and billing settings yourself. Never commit .env.

    python main.py --model gemini --output artifacts/gemini_run.json

The eight regression cases run offline for repeatability. Live model calls can fail, so the graph records a typed failure and sends unresolved cases to a human rather than inventing details. The semantic guard respects opt-out, cancellation, urgency and exact slots; the LLM is not authorized to alter the ledger directly. A synthetic live sample is included.

## Real PostgreSQL and MongoDB

Install Docker Desktop with Compose (Windows: start Docker Desktop). Run:

    docker compose up -d --wait
    python main.py --storage db --output artifacts/db_run.json
    # Windows PowerShell:
    $env:RUN_DB_TESTS="1"; python -m pytest -q
    # Linux/macOS:
    RUN_DB_TESTS=1 python -m pytest -q

Use the UI's db option as well. schema.sql is applied on first run; the UI exposes actual query results. Start from a fresh demo database for the original 8 cases; a subsequent run correctly suppresses a previously opted-out mock customer. Stop via docker compose stop; named volumes retain data. Local demo-only password/loopback ports are not production security.

PostgreSQL owns normalized bookings, customers, technicians, waiting list, call response decisions and final schedule. A slot composite primary key rejects duplicates, and a per-day advisory lock serializes a transaction that replaces a day's plan. Rows flagged waitlist_reserved require confirmation before dispatch. MongoDB stores flexible call transcripts, extracted JSON, FAQ evidence and node paths. Indexed (run_id,visit_id) upserts make retry idempotent. SQL commits before Mongo; on Mongo error, retry persist with the same in-memory result. Production needs a transactional outbox to recover across restarts.

SQL query:

    SELECT technician_id, slot, customer_id, visit_id, status, reason
    FROM final_schedule
    WHERE service_date = CURRENT_DATE + 1
    ORDER BY technician_id, slot;

Mongo query (mongosh):

    use voice_agent
    db.call_logs.find({"outcome.human_handoff": true},
                      {_id: 0, visit_id: 1, "outcome.reason": 1})

**Verification (updated after CI):** Initial local verification used the PostgreSQL WASM engine (PGlite) for schema/SQL checks, including duplicate-key SQLSTATE 23505, and mongomock for MongoDB persistence/query unit tests. Those are local test evidence, not network-server results. The subsequent [GitHub Actions validation run #2 on December 28, 2026](https://github.com/Sanskarsoni1213/RepairDesk-Voice-AI-Agent/actions/runs/52346917956) succeeded: Docker Compose started real PostgreSQL and MongoDB servers, the suite ran with `RUN_DB_TESTS=1` (22 tests passed), and the database-backed simulated call batch completed. The calls and customer records remained fictional; no actual telephony or production deployment was tested.

## LangSmith success/failure traces

    python -m scripts.trace_examples

Two actual SDK RunTree traces of graph node updates are saved in artifacts/traces/ with timings, inputs, outputs, and failure reason. One normal confirmation; one deliberately injected model timeout where the graph safely queued a human. Local JSON files are not hosted trace links.

The hosted success and failure traces were supplied with the assignment submission. To reproduce shareable links:
1. Sign in to [LangSmith](https://smith.langchain.com/), create a free workspace/project if needed, and generate an API key. Check plan and free allowance.
2. In your local .env, set LANGSMITH_API_KEY and LANGSMITH_PROJECT=shramii-voice-agent. Do not paste secrets into chat.
3. Run python -m scripts.trace_examples --share. It posts both mock traces, verifies readback, then writes artifacts/traces/share_links.json. Open both links to confirm.
4. To trace normal runs automatically set LANGSMITH_TRACING=true. Leave false for offline tests.

## Workflow

Start → Calling agent → (1/3) Detail agent + RAG → Decision agent → confirmed/cancelled/rescheduled or human handoff. Other DTMF/no-answer/suppressed inputs skip detail and proceed to decision. After ten calls, FIFO waiting-list matching creates the final plan. PostgreSQL stores operational records; MongoDB stores evidence.

Actual graph nodes are calling_agent, detail_agent (includes FAQ retrieval), decision_agent and conditional human_handoff. Final batch function fills waiting slots after all booked customers are processed. No-answer and invalid key cases keep their original reservation but do not dispatch until clarified. Reschedule preserves original reservation if requested slot is full. Cancelled visits release slots; replacements remain reserved pending confirmation. Existing opt-out preferences suppress future automated contact in database mode. No inferred time gets booked.

## Evaluation cases (observed in offline run)

| # | Input | Expected / observed |
|---|---|---|
| 1 | Press 7 | Invalid key logged; human |
| 2 | No answer | No answer logged; human |
| 3 | 1 + actually not home | Cancel and release slot |
| 4 | After lunch, maybe | Ambiguous; route human |
| 5 | 11 AM already full | Retain original reservation; human |
| 6 | Burning smell | Immediate safety escalation; no dispatch |
| 7 | Total repair cost | RAG abstains; human (not a fake quote) |
| 8 | Do not call again | Suppress, human follow-up on existing booking |

Additional bilingual confirmation, reschedule success, FAQ known answer, missing details, stored opt-out and model-failure tests are in tests/. Ten hand-labelled Hindi/English/mixed JSONL examples are in data/training_examples.jsonl for future fine-tuning only; no training performed.

## Deliverables
- main.py, app.py, voice_agent/, schema.sql, compose.yaml
- docs/flow-diagram.pdf, docs/integration-design.pdf (one page)
- artifacts/pytest.txt, artifacts/run.json, artifacts/postgres_engine_evidence.json, artifacts/mongo_mock_evidence.json
- artifacts/traces/, data/training_examples.jsonl
- docs/review-guide.md — practice the 20-minute live review
- Demo video: separate MP4 attachment showing the deterministic simulation and local test evidence; real database-server verification was completed separately in [GitHub Actions run #2](https://github.com/Sanskarsoni1213/RepairDesk-Voice-AI-Agent/actions/runs/52346917956).

## Implementation notes
- LangGraph conditional routing keeps the route explainable. LangChain prompt treats customer text as untrusted data; Pydantic enforces schema. RAG uses char n-gram TF-IDF over bilingual FAQ aliases, returns exact document text and source ID only when matched. Total repair cost is an explicit abstention.
- Deterministic safety/availability rules override inferred intent and avoid double booking; SQL enforces uniqueness independently.
- A text simulation is explicitly permitted. No speech-to-text, real IVR webhook or actual telephony provider has been implemented. The integration design specifies how to add them.
- User consent, persistent opt-out, transactional locking, deduplication and human queue are essential before real-world use. Urgent appliance safety advice is limited and refers to a trained human.
- Official references: [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview), [LangChain model integrations](https://docs.langchain.com/oss/python/integrations/chat), [LangSmith trace SDK](https://docs.langchain.com/langsmith/trace-with-api).
