"""PostgreSQL stores operational records and guards uniqueness; MongoDB stores flexible evidence."""
from __future__ import annotations
import os
from pathlib import Path
from psycopg import connect
from pymongo import MongoClient

ROOT=Path(__file__).resolve().parents[1]
SCHEDULE_QUERY = """
SELECT technician_id, slot, customer_id, visit_id, status, reason
FROM final_schedule WHERE service_date = %s ORDER BY technician_id, slot
"""
HUMAN_QUERY = {"outcome.human_handoff":True}


def get_suppressed_customers(dsn: str | None=None) -> set[str]:
    dsn=dsn or os.getenv("POSTGRES_DSN","postgresql://voice:voice_demo@localhost:5432/voice")
    with connect(dsn) as pg:
        pg.execute((ROOT/"schema.sql").read_text())
        return {row[0] for row in pg.execute("SELECT customer_id FROM customers WHERE do_not_call=true").fetchall()}


def persist(result: dict, dsn: str | None=None, mongo_uri: str | None=None, mongo_db: str|None=None):
    dsn=dsn or os.getenv("POSTGRES_DSN","postgresql://voice:voice_demo@localhost:5432/voice")
    mongo_uri=mongo_uri or os.getenv("MONGO_URI","mongodb://localhost:27017")
    mongo_db=mongo_db or os.getenv("MONGO_DB","voice_agent")
    date=result["service_date"]
    run=result["run_id"]
    with connect(dsn) as pg:
        with pg.cursor() as cur:
            cur.execute((ROOT/"schema.sql").read_text())
            # serialize replanning per date, so overlapping runs cannot leave partial competing schedules
            cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",(date,))
            for t in result["technicians"]:
                cur.execute("INSERT INTO technicians VALUES (%s,%s) ON CONFLICT (technician_id) DO NOTHING",(t["technician_id"],t["name"]))
            for v in result["visits"]:
                cur.execute("INSERT INTO customers (customer_id,name) VALUES (%s,%s) ON CONFLICT (customer_id) DO NOTHING",(v["customer_id"],v["customer_name"]))
                cur.execute("INSERT INTO visits (service_date,visit_id,customer_id,technician_id,slot,appliance) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (service_date,visit_id) DO UPDATE SET technician_id=EXCLUDED.technician_id,slot=EXCLUDED.slot",(date,v["visit_id"],v["customer_id"],v["technician_id"],v["slot"],v["appliance"]))
            for w in result["waiting_list"]:
                cur.execute("INSERT INTO customers (customer_id,name) VALUES (%s,%s) ON CONFLICT (customer_id) DO NOTHING",(w["customer_id"],w["customer_name"]))
                cur.execute("INSERT INTO waiting_list (service_date,customer_id,preferred_slot,appliance) VALUES (%s,%s,%s,%s) ON CONFLICT (service_date,customer_id) DO NOTHING",(date,w["customer_id"],w["slot"],w["appliance"]))
            for state in result["results"]:
                v=state["visit"]; o=state["outcome"]; c=state["call"]
                cur.execute("INSERT INTO call_responses (run_id,service_date,visit_id,raw_key,choice,decision,reason,human_handoff) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (run_id,visit_id) DO NOTHING",(run,date,v["visit_id"],c["choice"],state["call_choice"],o["decision"],o["reason"],o["human_handoff"]))
                if o["opted_out"]: cur.execute("UPDATE customers SET do_not_call=true WHERE customer_id=%s",(v["customer_id"],))
            cur.execute("DELETE FROM final_schedule WHERE service_date=%s",(date,))
            for r in result["schedule"]:
                cur.execute("INSERT INTO final_schedule (service_date,technician_id,slot,customer_id,visit_id,status,reason) VALUES (%s,%s,%s,%s,%s,%s,%s)",(date,r["technician_id"],r["slot"],r["customer_id"],r["visit_id"],r["status"],r["reason"]))
            cur.execute(SCHEDULE_QUERY,(date,))
            pg_rows=[dict(zip([c.name for c in cur.description],row)) for row in cur.fetchall()]
    # Same run_id links the stores. SQL commits first; retry persist with the same result on Mongo failure.
    with MongoClient(mongo_uri,serverSelectionTimeoutMS=4000) as mongo:
        mongo_evidence=persist_documents(result,mongo[mongo_db].call_logs)
    return {"postgres_schedule":pg_rows,**mongo_evidence}


def persist_documents(result: dict, collection):
    """Same code path used by PyMongo and the lightweight test double."""
    run=result["run_id"]; date=result["service_date"]
    collection.create_index([("run_id",1),("visit_id",1)],unique=True)
    collection.create_index([("outcome.human_handoff",1)])
    for state in result["results"]:
        doc={"run_id":run,"service_date":date,"visit_id":state["visit"]["visit_id"],"transcript":state["messages"],
             "extracted":state.get("details"),"decision_log":state["route"],"faq":state.get("faq"),
             "outcome":state["outcome"],"extraction_mode":state.get("extraction_mode")}
        collection.replace_one({"run_id":run,"visit_id":doc["visit_id"]},doc,upsert=True)
    human=list(collection.find({"run_id":run,**HUMAN_QUERY},{"_id":0,"visit_id":1,"outcome.reason":1}))
    sample=collection.find_one({"run_id":run,"visit_id":"V09"},{"_id":0})
    return {"mongo_human_cases":human,"sample_document":sample}
