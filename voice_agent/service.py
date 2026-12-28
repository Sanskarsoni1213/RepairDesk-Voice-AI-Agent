from __future__ import annotations
from datetime import date, timedelta
from uuid import uuid4
from langsmith import traceable
from .fixtures import mock_visits,mock_waiting_list,mock_calls
from .graph import build_graph
from .scheduler import Ledger
from .models import CallInput


@traceable(name="repair_visit_workflow",run_type="chain")
def invoke_visit(graph, visit: dict, call: dict, config: dict | None=None):
    # LangGraph nodes produce child runs automatically when tracing enabled.
    return graph.invoke({"visit":visit,"call":call},config=config)


def run_day(calls: dict | None=None, mode: str="offline", service_date: str | None=None, suppressed_ids: set[str] | None=None):
    visits=mock_visits()
    calls=mock_calls() if calls is None else calls
    waiting=mock_waiting_list()
    ledger=Ledger(visits)
    graph=build_graph(ledger,mode)
    run_id=str(uuid4())
    results=[]
    for v in visits:
        c=calls.get(v.visit_id,CallInput())
        if not isinstance(c,CallInput): c=CallInput.model_validate(c)
        if v.customer_id in (suppressed_ids or set()): c=c.model_copy(update={"choice":None,"response":"","suppressed":True})
        result=invoke_visit(graph,v.model_dump(),c.model_dump(),{"run_name":f"{v.visit_id}-case-{c.case or 'baseline'}","tags":["mock-data",mode]})
        results.append(result)
    remaining=ledger.fill_waitlist(waiting)
    return {"run_id":run_id,"service_date":service_date or str(date.today()+timedelta(days=1)),
       "simulation":True,"model_mode":mode,"visits":[v.model_dump() for v in visits],
       "technicians":[{"technician_id":f"T{i}","name":f"Technician {i}"} for i in range(1,4)],
       "waiting_list":waiting,"results":results,"schedule":ledger.schedule(),"waiting_remaining":remaining}
