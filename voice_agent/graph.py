from langgraph.graph import StateGraph, START, END
from .models import AgentState, Visit, CallInput
from .extraction import extract, offline_extract
from .rag import FAQRetriever
from .scheduler import Ledger

MENU="Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule."
DETAIL_PROMPT="Please tell me the appliance problem, nearest landmark, and exact preferred time (09:00 / 11:00 / 14:00 / 16:00). Hindi or English is fine."
RESPONSE={
  "confirm":"Thank you. I'll collect a few details before confirming.",
  "cancel":"Your tomorrow visit will be cancelled.",
  "reschedule":"No problem. Let's check another time.",
  "no_answer":"No answer recorded. A human can follow up.",
  "invalid_key":"Invalid selection. Please use 1, 2 or 3. Human follow-up queued.",
  "suppressed":"Automated contact suppressed by an existing do-not-call preference."
}

def build_graph(ledger: Ledger, mode: str="offline"):
    rag=FAQRetriever()

    def calling_agent(state: AgentState):
        call=CallInput.model_validate(state["call"])
        key=call.choice.strip() if call.choice is not None else None
        choice={"1":"confirm","2":"cancel","3":"reschedule",None:"no_answer","":"no_answer"}.get(key,"invalid_key")
        if call.suppressed:
            return {"call_choice":"suppressed","messages":[{"speaker":"system","text":RESPONSE["suppressed"]}],"route":["calling_agent"]}
        msgs=[{"speaker":"agent","text":MENU},{"speaker":"customer","text":key if key else "[no answer]"},{"speaker":"agent","text":RESPONSE[choice]}]
        return {"call_choice":choice,"messages":msgs,"route":["calling_agent"]}

    def detail_agent(state: AgentState):
        call=CallInput.model_validate(state["call"])
        msgs=state["messages"]+[{"speaker":"agent","text":DETAIL_PROMPT},{"speaker":"customer","text":call.response}]
        try:
            d, model_mode=extract(state["call_choice"],call.response,mode)
            q=rag.answer(d.question) if d.question else {}
            if q: msgs.append({"speaker":"agent","text":q["answer"]})
            return {"details":d.model_dump(),"faq":q,"messages":msgs,"extraction_mode":model_mode,"route":state["route"]+["detail_agent"]}
        except Exception as exc:
            # No silent fallback. Explicit handoff, preserve deterministic safety signal.
            guard=offline_extract(state["call_choice"],call.response)
            return {"details":guard.model_dump(),"faq":{},"messages":msgs,"extraction_error":type(exc).__name__,"extraction_mode":"failed","route":state["route"]+["detail_agent"]}

    def decision_agent(state: AgentState):
        o=ledger.decide(Visit.model_validate(state["visit"]),state["call_choice"],state.get("details",{}),state.get("faq",{}),bool(state.get("extraction_error")))
        return {"outcome":o.model_dump(mode="json"),"route":state["route"]+["decision_agent"],"messages":state["messages"]+[{"speaker":"agent","text":o.reason}]}

    def human_handoff(state: AgentState):
        return {"route":state["route"]+["human_handoff"],"messages":state["messages"]+[{"speaker":"system","text":"Queued for trained human; no automatic dispatch."}]}

    graph=StateGraph(AgentState)
    for name,node in [("calling_agent",calling_agent),("detail_agent",detail_agent),("decision_agent",decision_agent),("human_handoff",human_handoff)]:
        graph.add_node(name,node)
    graph.add_edge(START,"calling_agent")
    graph.add_conditional_edges("calling_agent",lambda s:"detail" if s["call_choice"] in {"confirm","reschedule"} else "decide",{"detail":"detail_agent","decide":"decision_agent"})
    graph.add_edge("detail_agent","decision_agent")
    graph.add_conditional_edges("decision_agent",lambda s:"human" if s["outcome"]["human_handoff"] else "done",{"human":"human_handoff","done":END})
    graph.add_edge("human_handoff",END)
    return graph.compile()
