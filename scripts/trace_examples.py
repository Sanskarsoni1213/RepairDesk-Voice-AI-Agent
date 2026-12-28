"""Collect real LangGraph node evidence via LangSmith RunTree.
Default saves locally; --share posts two trace trees to your LangSmith workspace.
The failure scenario is an explicitly injected model timeout, not an accidental error.
"""
import argparse,json,os
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
from dotenv import load_dotenv
load_dotenv()
from langsmith import Client,tracing_context
from langsmith.run_trees import RunTree
from voice_agent.fixtures import mock_visits
from voice_agent.graph import build_graph
from voice_agent.scheduler import Ledger
from voice_agent.models import CallInput

OUT=Path("artifacts/traces")
OUT.mkdir(parents=True,exist_ok=True)

def now(): return datetime.now(timezone.utc)

def serialize(run):
    return {"id":str(run.id),"trace_id":str(run.trace_id),"parent_run_id":str(run.parent_run_id) if run.parent_run_id else None,
        "name":run.name,"run_type":run.run_type,"start_time":run.start_time.isoformat(),"end_time":run.end_time.isoformat() if run.end_time else None,
        "inputs":run.inputs,"outputs":run.outputs,"error":run.error,"metadata":run.extra.get("metadata",{}),
        "children":[serialize(child) for child in run.child_runs]}

def trace_graph(scenario,client,project):
    v=mock_visits()[8]
    call=CallInput(choice="1",response="AC ठंडा नहीं कर रहा; landmark: मंदिर के पास; 2 PM")
    state={"visit":v.model_dump(),"call":call.model_dump()}
    fail=scenario=="provider_failure"
    kw={"ls_client":client} if client else {}
    root=RunTree(name=f"repair-agent-{scenario}",inputs=state.copy(),project_name=project,tags=["mock-data","assignment"],**kw)
    graph=build_graph(Ledger(mock_visits()),"offline")
    def capture():
        # Stream actual graph node updates, recording returned state and timings.
        # Disable automatic emission here; this SDK RunTree is our explicit trace.
        with tracing_context(enabled=False):
            stream=iter(graph.stream(state,stream_mode="updates"))
            while True:
                start=now()
                try: update=next(stream)
                except StopIteration: break
                for node, output in update.items():
                    child=root.create_child(name=node,inputs=state.copy(),start_time=start,tags=["graph-node"])
                    state.update(output)
                    child.end(outputs=output,error="Injected provider timeout" if node=="detail_agent" and output.get("extraction_error") else None,end_time=now())
    if fail:
        with patch("voice_agent.graph.extract",side_effect=TimeoutError("Injected provider timeout")): capture()
        assert state["outcome"]["human_handoff"] and state["extraction_error"]=="TimeoutError"
        root.end(outputs=state,error="Injected model timeout; graph safely queued human",metadata={"injected_failure":True,"human_handoff":True})
    else:
        capture()
        assert state["outcome"]["decision"]=="confirmed"
        root.end(outputs=state)
    return root

def main():
    p=argparse.ArgumentParser();p.add_argument("--share",action="store_true"); args=p.parse_args()
    client=None
    if args.share:
        if not os.getenv("LANGSMITH_API_KEY"): raise SystemExit("Set LANGSMITH_API_KEY locally in .env (never commit it).")
        client=Client()
    project=os.getenv("LANGSMITH_PROJECT","shramii-voice-agent")
    links=[]
    for scenario in ("success","provider_failure"):
        root=trace_graph(scenario,client,project)
        (OUT/f"{scenario}.json").write_text(json.dumps(serialize(root),ensure_ascii=False,indent=2,default=str))
        print(scenario,"recorded",root.id,"error:",bool(root.error),"children:",len(root.child_runs))
        if args.share:
            root.post(exclude_child_runs=False)
            client.flush()
            client.read_run(root.id)  # Don't claim hosted upload without readback.
            links.append({"scenario":scenario,"url":client.share_run(root.id),"run_id":str(root.id)})
    if links:
        (OUT/"share_links.json").write_text(json.dumps(links,indent=2))
        print(json.dumps(links,indent=2))
    else: print("Local LangSmith SDK trace trees saved; use --share for public links.")
if __name__=="__main__": main()
