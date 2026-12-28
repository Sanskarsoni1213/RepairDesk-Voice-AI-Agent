import mongomock
from voice_agent.service import run_day
from voice_agent.storage import persist_documents

def test_mongo_document_query_and_idempotency():
    r=run_day(service_date="2026-12-29")
    coll=mongomock.MongoClient().voice_agent.call_logs
    evidence=persist_documents(r,coll)
    assert coll.count_documents({})==10
    assert len(evidence["mongo_human_cases"])==7
    assert evidence["sample_document"]["extracted"]["preferred_slot"]=="14:00"
    persist_documents(r,coll)
    assert coll.count_documents({})==10
