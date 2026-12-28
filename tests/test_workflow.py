import json
from pathlib import Path
import pytest
from voice_agent.fixtures import mock_visits, mock_waiting_list, mock_calls
from voice_agent.models import CallInput, ExtractedDetails
from voice_agent.graph import build_graph
from voice_agent.scheduler import Ledger
from voice_agent.service import run_day
from voice_agent.rag import FAQRetriever
from voice_agent.extraction import extract

@pytest.fixture(scope="module")
def result():
    return run_day(service_date="2026-12-29")

@pytest.mark.parametrize("case,decision,reason,route_human",[
    (1,"human_review","Invalid key",True),
    (2,"human_review","No answer",True),
    (3,"cancelled","cancelled",False),
    (4,"human_review","ambiguous",True),
    (5,"human_review","full",True),
    (6,"human_review","Urgent",True),
    (7,"human_review","no grounded answer",True),
    (8,"opt_out","do-not-call",True),
])
def test_required_cases(result,case,decision,reason,route_human):
    s=next(x for x in result["results"] if x["call"]["case"]==case)
    assert s["outcome"]["decision"]==decision
    assert reason in s["outcome"]["reason"]
    assert s["outcome"]["human_handoff"]==route_human
    assert ("human_handoff" in s["route"])==route_human
    assert s["messages"][0]["speaker"]=="agent"
    if case==7:
        assert s["faq"]["found"] is False
        assert s["faq"]["source"] is None
    if case==8: assert s["outcome"]["opted_out"] is True

def test_bilingual_confirmation(result):
    s=result["results"][8]
    assert s["details"]["language"]=="mixed"
    assert s["details"]["preferred_slot"]=="14:00"
    assert s["details"]["landmark"] and s["details"]["appliance_problem"]
    assert s["outcome"]["decision"]=="confirmed"

def test_no_duplicate_slots_and_waitlist(result):
    rows=result["schedule"]
    assert len(rows)==len({(r["technician_id"],r["slot"]) for r in rows})
    wait=[x for x in rows if x["status"]=="waitlist_reserved"]
    assert {x["customer_id"] for x in wait}=={"W01","W02"}
    assert all(x["status"]!="confirmed" for x in wait)
    assert len(result["waiting_remaining"])==2
    assert len(result["visits"])==10
    assert len(result["technicians"])==3
    assert len(result["results"])==10

def test_supported_reschedule():
    visits=mock_visits()
    ledger=Ledger(visits)
    graph=build_graph(ledger)
    s=graph.invoke({"visit":visits[0].model_dump(),"call":CallInput(choice="3",response="Fridge not cooling; near City Park; 4 PM").model_dump()})
    assert s["outcome"]["decision"]=="rescheduled"
    assert s["outcome"]["slot"]=="16:00"
    assert s["outcome"]["technician_id"]=="T2"
    assert ("T1","09:00") in ledger.freed
    assert ("T2","16:00") in ledger.reservations

def test_known_faq_answer_and_unknown():
    faq=FAQRetriever()
    known=faq.answer("What is the inspection fee?")
    assert known["found"] and known["source"]=="FAQ-01" and "₹199" in known["answer"]
    unknown=faq.answer("How much will the repair cost?")
    assert not unknown["found"] and unknown["source"] is None
    assert not faq.answer("Can I purchase a helicopter?")["found"]

def test_known_faq_keeps_valid_booking():
    v=mock_visits()[0]; graph=build_graph(Ledger(mock_visits()))
    s=graph.invoke({"visit":v.model_dump(),"call":CallInput(choice="1",response="Fridge not cooling; near City Park; 9 AM. What is the inspection fee?").model_dump()})
    assert s["faq"]["found"] and s["outcome"]["decision"]=="confirmed"

def test_invalid_key_no_detail(result):
    for i in (0,1,9): assert "detail_agent" not in result["results"][i]["route"]

def test_missing_detail():
    v=mock_visits()[0]; graph=build_graph(Ledger(mock_visits()))
    s=graph.invoke({"visit":v.model_dump(),"call":CallInput(choice="1",response="Fridge not cooling").model_dump()})
    assert s["outcome"]["human_handoff"] and "missing" in s["outcome"]["reason"]

def test_training_samples():
    rows=[json.loads(line) for line in (Path(__file__).resolve().parents[1]/"data/training_examples.jsonl").read_text().splitlines()]
    assert len(rows)==10
    for row in rows: ExtractedDetails.model_validate(row["output"])

def test_model_failure_routes_human(monkeypatch):
    import voice_agent.graph as module
    def fail(*args): raise RuntimeError("simulated model service unavailable")
    monkeypatch.setattr(module,"extract",fail)
    v=mock_visits()[0]; graph=build_graph(Ledger(mock_visits()))
    s=graph.invoke({"visit":v.model_dump(),"call":CallInput(choice="1",response="Fridge not cooling; near City Park; 9 AM").model_dump()})
    assert s["extraction_error"]=="RuntimeError"
    assert s["outcome"]["human_handoff"]

def test_urgent_optout_preserved():
    v=mock_visits()[0]; graph=build_graph(Ledger(mock_visits()))
    s=graph.invoke({"visit":v.model_dump(),"call":CallInput(choice="1",response="AC burning smell; do not call me again").model_dump()})
    assert s["outcome"]["human_handoff"] and s["outcome"]["opted_out"]

def test_graph_edges():
    nodes=build_graph(Ledger(mock_visits())).get_graph().nodes
    assert set(["calling_agent","detail_agent","decision_agent","human_handoff"]).issubset(nodes)

def test_saved_optout_suppresses_future_contact():
    r=run_day(suppressed_ids={"C08"})
    s=r["results"][7]
    assert s["call_choice"]=="suppressed"
    assert s["outcome"]["opted_out"] and s["outcome"]["human_handoff"]
    assert not any("Press 1" in m["text"] for m in s["messages"])
