import os
from dotenv import load_dotenv
load_dotenv()
import streamlit as st
from voice_agent.fixtures import mock_calls
from voice_agent.service import run_day
from voice_agent.storage import persist,get_suppressed_customers

st.set_page_config(page_title="RepairDesk • Voice Agent",page_icon="🔧",layout="wide")
st.title("RepairDesk — Voice AI agent")
st.caption("Shramii AI/ML Internship assignment · Fictional data only · No real telephone calls")
with st.sidebar:
    st.subheader("Simulation settings")
    model=st.selectbox("Extraction backend",["offline","gemini"],index=0,help="Offline = deterministic LangChain adapter; Gemini = live structured output with your Google API key.")
    storage=st.selectbox("Storage",["memory","db"],help="db requires PostgreSQL and MongoDB running.")
    st.info("1 = Confirm  · 2 = Cancel · 3 = Reschedule. Invalid and unanswered calls also recorded.")
    custom=st.checkbox("Customize one customer")
    calls=mock_calls()
    if custom:
        vid=st.selectbox("Visit",list(calls)); choice=st.text_input("Key (blank = no answer)",value=calls[vid].choice or "")
        detail=st.text_area("Customer reply",value=calls[vid].response)
        calls[vid]=dict(choice=choice or None,response=detail)
    submit=st.button("Run tomorrow’s 10 calls",type="primary",use_container_width=True)
if submit:
    with st.spinner("Running calling → detail → decision graph..."):
        try:
            r=run_day(calls,model,suppressed_ids=get_suppressed_customers() if storage=='db' else None)
            if storage=="db": r["database_evidence"]=persist(r)
            st.session_state["result"]=r
        except Exception as exc:
            st.error(f"Run could not finish: {type(exc).__name__}. Check connection/configuration.")
if "result" not in st.session_state:
    st.info("Click Run to see the eight required edge cases and tomorrow’s schedule.")
else:
    r=st.session_state["result"]; results=r["results"]
    a,b,c,d=st.columns(4)
    a.metric("Calls logged",len(results)); b.metric("Human queues",sum(s["outcome"]["human_handoff"] for s in results))
    c.metric("Confirmed dispatch",sum(row["status"]=="confirmed" for row in r["schedule"]))
    d.metric("Waitlist reserved",sum(row["status"]=="waitlist_reserved" for row in r["schedule"]))
    tabs=st.tabs(["Call results","Technician schedule","Human queue","FAQ / JSON","DB evidence"])
    with tabs[0]:
        st.dataframe([{"Case":s["call"]["case"],"Customer":s["visit"]["customer_name"],"Key":s["call"]["choice"],"Choice":s["call_choice"],"Decision":s["outcome"]["decision"],"Reason":s["outcome"]["reason"]} for s in results],hide_index=True,use_container_width=True)
        pick=st.selectbox("Inspect a transcript",[s["visit"]["visit_id"] for s in results]); selected=next(s for s in results if s["visit"]["visit_id"]==pick)
        st.write(" → ".join(selected["route"]))
        for m in selected["messages"]: st.chat_message("user" if m["speaker"]=="customer" else "assistant").write(m["text"])
    with tabs[1]:
        st.caption("Only confirmed rows dispatch. Waiting-list reservations require confirmation; human cases remain reserved but do not dispatch.")
        st.dataframe(r["schedule"],hide_index=True,use_container_width=True); st.subheader("Still waiting"); st.dataframe(r["waiting_remaining"],hide_index=True)
    with tabs[2]: st.dataframe([s["outcome"] for s in results if s["outcome"]["human_handoff"]],hide_index=True,use_container_width=True)
    with tabs[3]:
        pick2=st.selectbox("Structured output", [s["visit"]["visit_id"] for s in results if "details" in s],key="details"); s=next(s for s in results if s["visit"]["visit_id"]==pick2)
        st.json({"details":s.get("details"),"faq":s.get("faq"),"extraction_mode":s.get("extraction_mode")})
    with tabs[4]:
        if "database_evidence" in r: st.json(r["database_evidence"])
        else: st.info("Start Compose and choose db to show actual SQL query results and MongoDB document/query.")
