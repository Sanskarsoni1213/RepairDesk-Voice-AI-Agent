"""Exercise real document-writing code against mongomock, NOT a MongoDB server."""
import json
from pathlib import Path
import mongomock
from voice_agent.storage import persist_documents
r=json.loads(Path("artifacts/run.json").read_text())
collection=mongomock.MongoClient().voice_agent.call_logs
evidence=persist_documents(r,collection)
assert collection.count_documents({})==10 and len(evidence["mongo_human_cases"])==7
Path("artifacts/mongo_mock_evidence.json").write_text(json.dumps({"engine":"mongomock test double; real PyMongo connection in db mode","document_count":10,**evidence},ensure_ascii=False,indent=2,default=str))
print("Mongo query and document persistence path passed (test double).")
