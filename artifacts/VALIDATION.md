# Verified integration and hosted traces

**Sanskar Soni — Shramii Voice AI Agent assignment**

## Live integration result (28 December 2026)

- [GitHub Actions run #2 — Success](https://github.com/Sanskarsoni1213/RepairDesk-Voice-AI-Agent/actions/runs/52346917956), commit eebca0d, duration 1m 27s. Workflow starts actual PostgreSQL and MongoDB containers, runs the regression suite with RUN_DB_TESTS=1, exercises a database-backed call batch, and publishes mock LangSmith traces.
- [Run #1 database test log](https://github.com/Sanskarsoni1213/RepairDesk-Voice-AI-Agent/actions/runs/52345822493/job/161900565275#step:6:15): 22 passed in 1.40s, including the live database integration test. Its only failing step was the deprecated LangSmith read API. The subsequent successful run fixes it using SmithDB v2.
- The original local demo records the initial offline and local test-double evidence. The successful hosted CI run separately verifies real database servers. The one-day validation artifact contains the database-backed batch output and share link JSON.

## Hosted LangSmith traces (synthetic data only)

| Scenario | Trace |
|---|---|
| Successful bilingual confirmation | [Public trace](https://aws.smith.langchain.com/public/50aa2a0f-503c-46b8-a2e7-b59a46cad2ee/r) |
| Injected provider timeout, safely escalated to human | [Public trace](https://aws.smith.langchain.com/public/0b1a1d2f-e159-4800-8ea6-1c7d7337023b/r) |

Both public run IDs were verified by the v2 SDK before the workflow succeeded. The provider-failure trace was also reviewed in the browser and shows calling_agent, detail_agent, decision_agent and human_handoff. The success link was created and verified via API; the cloud browser encountered a transient LangSmith frontend module-loading error when trying to display it.

The temporary GitHub Actions secret and dedicated CI service key were removed after successful validation. To repeat hosted tracing, configure a new authorized LangSmith key locally or as an encrypted repo secret; do not commit it.
