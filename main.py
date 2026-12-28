import argparse,json,os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
from voice_agent.service import run_day
from voice_agent.storage import persist,get_suppressed_customers
from voice_agent.fixtures import mock_calls


def main():
    p=argparse.ArgumentParser(description="Run fictional repair-visit calls, route, and schedule.")
    p.add_argument("--model",choices=["offline","gemini"],default=os.getenv("MODEL_MODE","offline"))
    p.add_argument("--storage",choices=["memory","db"],default=os.getenv("STORAGE_MODE","memory"))
    p.add_argument("--output",default="artifacts/run.json")
    args=p.parse_args()
    r=run_day(mode=args.model,suppressed_ids=get_suppressed_customers() if args.storage=='db' else None)
    if args.storage=="db":
        r["database_evidence"]=persist(r)
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    for s in r["results"]:
        print(f'{s["visit"]["visit_id"]} | {s["outcome"]["decision"]:12} | {s["outcome"]["reason"]}')
    print("\nTOMORROW'S SCHEDULE")
    for row in r["schedule"]: print(f'{row["technician_id"]} {row["slot"]} | {row["customer_name"]} | {row["status"]}')
    print("\nSaved",out)

if __name__=="__main__": main()
