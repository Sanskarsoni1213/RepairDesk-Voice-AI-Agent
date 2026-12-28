# Before submitting to Shramii

Deadline: Dec 30, 2026, about 9:19 PM IST (two days after receipt).
Do not email until you've reviewed the project, run the commands and can explain the code.

1. Extract this ZIP, set up Python venv, install requirements, run python main.py and python -m pytest -q.
2. Run python -m streamlit run app.py and explore the tabs. Read docs/review-guide.md.
3. To demonstrate both actual servers, start Docker Desktop, docker compose up -d --wait, then python main.py --storage db --output artifacts/db_run.json. Run the DB integration test with RUN_DB_TESTS=1. The included PGlite/mongomock evidence is explicitly limited; replace with real server evidence if possible.
4. Sign in to LangSmith, create a workspace API key; copy .env.example to .env and set LANGSMITH_API_KEY and LANGSMITH_PROJECT. Run python -m scripts.trace_examples --share. Open both share links. Never commit your key.
5. Create a GitHub repository in your own account. Include README, code, docs, data and sanitized artifacts. Do not include .env, virtualenv, node_modules, API keys, real contacts or local files. Make it accessible to Shramii (public only if you approve visibility, otherwise provide private collaborator access).
6. Review the attached 3-minute demo MP4. It uses generated English narration and actual recorded results; the integration test and hosted LangSmith links are not claimed complete. If possible, record a brief screen capture of the true server run and include that evidence.
7. Send HR the GitHub repository link, demo video/link, success/failure LangSmith links and your full name. Include the flow/integration PDFs, test results and JSONL in repo. No email has been sent.

## Suggested submission email (finish only once links and evidence are verified)

Subject: Voice AI Agent Assignment – Sanskar Soni

Dear Team Shramii,

Thank you for the opportunity. I am submitting my Voice AI Agent assignment for the AI/ML Internship.

Repository: [GitHub URL]
Demo video: [video link or attachment]
LangSmith successful trace: [verified link]
LangSmith failure trace: [verified link]

The repository contains the setup steps, flow chart, integration design, test results and ten JSONL examples. I used mock data and a text-based calling simulation. I am available to explain the implementation in the technical review.

Regards,
Sanskar Soni
