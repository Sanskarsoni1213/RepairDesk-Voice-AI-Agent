# 20-minute technical review prep

Use this to understand and demonstrate your work. Do not memorize a fake claim: this version was created with AI coding assistance; the submission is a text simulation.

## 0–3 min — problem and architecture
- Ten booked visits, three techs, four fictional waiting customers. A simulated keypad choice starts each run. LangGraph routes state to nodes conditionally, so invalid input skips details.
- State keys: visit, call, call_choice, messages, details, FAQ, outcome, route. Pydantic validates input and output.
- Why LangGraph instead of a linear chain? Branches for cancellation, no answer, detail extraction, human. Explicit state and node sequence are auditable.
- Why LangChain? Extraction prompt and native structured output in Gemini mode; offline adapter is deterministic for repeatable tests. The model never writes bookings.

## 3–7 min — RAG and extraction
- FAQRetriever converts aliases into character TF-IDF vectors, compares cosine scores, retrieves best alias if threshold ≥ .47, returns exact answer and source ID. No invented total repair price. A visit/inspection fee is not total repair cost.
- JSON keys: problem, landmark, exact slot, intent, urgent, ambiguous_time, question and language.
- Missing fields remain null. Ambiguous time is human. Hindi/Hinglish supported using bilingual patterns and live Gemini for broader utterances.
- Prompt injection protection: customer utterance is data; structured schema and deterministic booking rules limit model. Not a guarantee against all attacks.

## 7–12 min — scheduling and databases
- Initial ledger has unique (technician,slot) reservations. Human cases stay reserved but are not dispatched. Cancellation releases an exact slot; reschedule only when new slot is free. Urgent/opt-out paths do not dispatch.
- FIFO waiting list chooses explicitly freed matching slots. Waiting-list rows require manual confirmation before dispatch.
- SQL composite PK (service_date, technician_id, slot) is a final guard independent of Python. Show duplicate insert SQLSTATE 23505. PostgreSQL normalized fixed fields, constraints, transactions. MongoDB flexible transcripts and evolving JSON.
- Why advisory lock? Serialize replanning by day. If SQL succeeded and Mongo failed, retry same run ID upserts; production outbox/reconciliation. Real distributed scheduling requires transactional booking-version compare-and-set, not just in-memory ledger.
- Explain the verification stages accurately: initial local checks used PGlite (real PostgreSQL WASM engine, not a network-server integration test) and mongomock (MongoDB test double). Later [GitHub Actions validation run #2](https://github.com/Sanskarsoni1213/RepairDesk-Voice-AI-Agent/actions/runs/52346917956) started real PostgreSQL and MongoDB through Docker Compose, enabled `RUN_DB_TESTS=1`, passed all 22 tests and completed the database-backed simulated call batch. Distinguish actual database servers from fictional calls and customer records; real telephony and production deployment were not implemented.

## 12–16 min — edge cases
- 7 invalid → human; blank → no answer. 1 + not home → cancel. After lunch maybe → unclear; 11 AM occupied by all technicians → no override.
- Burning smell → urgent, trained human. Unknown total cost → abstain. Do-not-call → store preference and skip future simulated calls in db mode.
- Show successful Hindi confirmation, one reschedule test and waiting list rows.
- Explain success trace and intentionally injected provider timeout trace. Failed model stage routes to human; trace marks outage without crashing booking system.

## 16–20 min — integration and questions
- REST booking API obtains visits using event ID; webhook records callbacks. Verify signature, idempotency, retries, no repeated opt-out contact.
- Actual telephony integration design only: mock DTMF/text adapter can later be Twilio/Exotel plus STT/TTS; only consented numbers.
- Future enhancements: real address validation, customer retry windows, per-technician skills, geospatial routing, durable checkpoint, human resolution endpoint, monitoring and rate limits. None is claimed as implemented.

Practice: python main.py, python -m pytest -q, python -m streamlit run app.py, python -m scripts.trace_examples.
If asked to change a rule, edit scheduler.decide and add a unit test.
