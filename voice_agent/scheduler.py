"""Deterministic reservation ledger. Only explicit cancellations release slots."""
from .models import Visit, Outcome, Decision, TECHNICIANS, SLOTS


class Ledger:
    def __init__(self, visits: list[Visit]):
        self.reservations = {(v.technician_id,v.slot):v.visit_id for v in visits}
        if len(self.reservations)!=len(visits): raise ValueError("Duplicate initial technician slots")
        self.rows: dict[str,dict] = {}
        self.freed: set[tuple[str,str]] = set()
        self.waiting_assignments = []

    def release(self, visit: Visit):
        key=(visit.technician_id,visit.slot)
        if self.reservations.get(key)==visit.visit_id:
            del self.reservations[key]
            self.freed.add(key)

    def decide(self, visit: Visit, choice: str, details: dict, faq: dict, failed: bool=False) -> Outcome:
        def outcome(decision,reason,*,human=False,optout=False,tech=None,slot=None):
            o=Outcome(visit_id=visit.visit_id,customer_id=visit.customer_id,decision=decision,reason=reason,
                      human_handoff=human,opted_out=optout,technician_id=tech,slot=slot,faq_answer=faq.get("answer"))
            if decision in (Decision.CONFIRMED,Decision.RESCHEDULED):
                self.rows[visit.visit_id]={"visit_id":visit.visit_id,"customer_id":visit.customer_id,
                     "customer_name":visit.customer_name,"technician_id":tech,"slot":slot,
                     "status":"confirmed","reason":reason}
            return o
        # Urgency is independent from contact consent.
        if details.get("urgent"):
            return outcome(Decision.HUMAN,"Urgent safety report; stop using appliance if safe and route to trained human immediately.",human=True,optout=details.get("intent")=="opt_out")
        if choice=="suppressed" or details.get("intent")=="opt_out":
            return outcome(Decision.OPT_OUT,"Respect do-not-call; suppress future automated contact and route existing booking to human.",human=True,optout=True)
        if choice=="cancel" or details.get("intent")=="cancel":
            self.release(visit)
            return outcome(Decision.CANCELLED,"Customer cancelled tomorrow's visit; free the original slot.")
        if choice in {"no_answer","invalid_key"}:
            return outcome(Decision.HUMAN,"No answer; retain reservation, do not dispatch until human follow-up." if choice=="no_answer" else "Invalid key; retain reservation, do not dispatch until human follow-up.",human=True)
        if failed:
            return outcome(Decision.HUMAN,"Detail extraction unavailable; retain reservation for human review.",human=True)
        if faq and not faq.get("found",False):
            return outcome(Decision.HUMAN,"FAQ has no grounded answer; retain reservation and route question to human.",human=True)
        if details.get("ambiguous_time"):
            return outcome(Decision.HUMAN,"Customer gave an ambiguous time; do not guess or dispatch.",human=True)
        if not all(details.get(x) for x in ("appliance_problem","landmark","preferred_slot")):
            return outcome(Decision.HUMAN,"Required problem, landmark or exact time missing; human clarification needed.",human=True)
        desired=details["preferred_slot"]
        if desired not in SLOTS:
            return outcome(Decision.HUMAN,"Requested time is not a supported slot.",human=True)
        if details.get("intent") not in {"confirm","reschedule"}:
            return outcome(Decision.HUMAN,"Unclear final customer intent.",human=True)
        if desired==visit.slot:
            return outcome(Decision.CONFIRMED,"Customer confirmed original time and supplied required details.",tech=visit.technician_id,slot=visit.slot)
        candidates=[(t,desired) for t in (visit.technician_id,*[x for x in TECHNICIANS if x!=visit.technician_id]) if (t,desired) not in self.reservations]
        if not candidates:
            return outcome(Decision.HUMAN,"Requested slot is full; preserve old reservation and offer human alternatives.",human=True)
        new=candidates[0]
        self.release(visit)
        self.reservations[new]=visit.visit_id
        self.freed.discard(new)
        return outcome(Decision.RESCHEDULED,"Requested exact slot is available; moved atomically in demo ledger.",tech=new[0],slot=new[1])

    def fill_waitlist(self, waiting: list[dict]):
        # Only use explicitly freed slots (not unresolved reservations). FIFO per eligible time.
        remaining=[]
        for w in waiting:
            match=next((key for key in sorted(self.freed,key=lambda x:(x[1],x[0])) if key[1]==w["slot"] and key not in self.reservations),None)
            if match is None:
                remaining.append(w)
                continue
            tech,slot=match
            vid="WL-"+w["customer_id"]
            self.reservations[match]=vid
            self.freed.remove(match)
            self.waiting_assignments.append({"visit_id":vid,"customer_id":w["customer_id"],"customer_name":w["customer_name"],
                "technician_id":tech,"slot":slot,"status":"waitlist_reserved","reason":"FIFO match to explicitly freed slot; follow-up confirmation required."})
        self.rows.update({r["visit_id"]:r for r in self.waiting_assignments})
        return remaining

    def schedule(self):
        rows=sorted(self.rows.values(),key=lambda r:(r["technician_id"],r["slot"]))
        assert len({(r["technician_id"],r["slot"]) for r in rows})==len(rows)
        return rows
