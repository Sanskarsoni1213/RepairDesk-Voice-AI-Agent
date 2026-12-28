"""True integration test against PostgreSQL and MongoDB started via Docker Compose."""
import os
import pytest
from psycopg import connect, errors
from voice_agent.service import run_day
from voice_agent.storage import persist

@pytest.mark.skipif(os.getenv("RUN_DB_TESTS")!="1",reason="Start Compose, then set RUN_DB_TESTS=1")
def test_database_integration():
    r=run_day(service_date="2026-12-29")
    evidence=persist(r)
    assert len(evidence["postgres_schedule"])==len(r["schedule"])
    assert len(evidence["mongo_human_cases"])==7
    assert evidence["sample_document"]["extracted"]["preferred_slot"]=="14:00"
    dsn=os.getenv("POSTGRES_DSN","postgresql://voice:voice_demo@localhost:5432/voice")
    with connect(dsn) as pg:
        with pytest.raises(errors.UniqueViolation):
            pg.execute("INSERT INTO final_schedule VALUES (%s,%s,%s,%s,%s,%s,%s)",
                ("2026-12-29","T3","14:00","C09","V-duplicate","confirmed","duplicate test"))
        pg.rollback()
    persist(r)  # retry same run ID is idempotent
