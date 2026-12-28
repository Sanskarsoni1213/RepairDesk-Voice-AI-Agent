"""Small bilingual retrieval-augmented FAQ. The context, not the model, owns prices."""
from __future__ import annotations
import json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from langchain_core.documents import Document

DATA = Path(__file__).resolve().parents[1] / "data" / "faq.json"


class FAQRetriever:
    def __init__(self):
        self.rows = json.loads(DATA.read_text(encoding="utf-8"))
        self.docs = [
            Document(page_content=row["answer"], metadata={"id":row["id"], "aliases":row["questions"]})
            for row in self.rows
        ]
        self.aliases = [(item, i) for i, row in enumerate(self.rows) for item in row["questions"]]
        self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=True)
        self.matrix = self.vectorizer.fit_transform([alias for alias, _ in self.aliases])

    def answer(self, question: str) -> dict:
        q = question.lower().strip()
        # Total repair cost is diagnostic-dependent; do not conflate it with a listed visit fee.
        if ("repair cost" in q or "total cost" in q or "मरम्मत" in q or "repair ka" in q) and not any(k in q for k in ("inspection","visit fee","filter cleaning","appliances","किन उपकरण")):
            return {"found":False,"source":None,"answer":"I don't know the total repair cost before diagnosis. A human will follow up."}
        similarities = cosine_similarity(self.vectorizer.transform([q]), self.matrix)[0]
        idx = int(similarities.argmax())
        score = float(similarities[idx])
        if score < 0.47:
            return {"found":False,"source":None,"answer":"I don't have that answer in our FAQ. A human will follow up.","score":round(score,3)}
        doc = self.docs[self.aliases[idx][1]]
        return {"found":True,"source":doc.metadata["id"],"answer":doc.page_content,"score":round(score,3)}
