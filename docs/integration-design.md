# Production integration (design only)

Booking platform → webhook gateway → LangGraph workflow → operations DB / evidence store → schedule dispatch + human review.

- API surface: GET /visits?date=tomorrow; POST /campaigns/confirm-visits (authenticated, idempotency key); POST /webhooks/call-status (signature + event ID); POST /webhooks/collect (DTMF/transcript, confidence); GET /schedule?date; POST /handoffs/:id/resolve (human RBAC).
- A durable queue triggers calls; provider callbacks correlate via visit_id/call_id. Opt-out checked before dial. DTMF/no-answer stored immediately. STT/TTS Hindi/English only when integrated and consented. LangGraph checkpoints + retry policy track state per call. Human handoff is an operations queue, with urgency priority.
- PostgreSQL: customers (consent), visits, technicians, waiting_list, call_responses, final_schedule. Unique (date, technician, slot), foreign keys, per-day planner lock, transaction for current booking/version and schedule. Add transactional outbox in production.
- MongoDB: call_logs contains transcript, extracted JSON, FAQ source, decision path, result; (run_id,visit_id) unique, human flag index.
- Security/failures: validate webhook signature, idempotency key, reject replay, encrypted secrets and least privilege. Timeout/no answer/wrong key, bad transcript, unknown FAQ, full slot → human hold. Urgent and opt-out never dispatch; opt-out suppresses future calls. Retry transient infrastructure failures with backoff; failed events to dead-letter queue, alert and replay. Outbox until Mongo evidence written; reconcile by run ID.
- Only confirmed schedule rows dispatched. Waiting-list slots require confirmation. No real calls or production endpoint in this mock submission.
