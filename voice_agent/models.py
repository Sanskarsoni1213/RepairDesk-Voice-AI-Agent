from __future__ import annotations

from enum import Enum
from typing import Literal, TypedDict, NotRequired

from pydantic import BaseModel, Field


SLOTS = ("09:00", "11:00", "14:00", "16:00")
TECHNICIANS = ("T1", "T2", "T3")


class CallChoice(str, Enum):
    CONFIRM = "confirm"
    CANCEL = "cancel"
    RESCHEDULE = "reschedule"
    NO_ANSWER = "no_answer"
    INVALID_KEY = "invalid_key"
    SUPPRESSED = "suppressed"


class Decision(str, Enum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"
    HUMAN = "human_review"
    OPT_OUT = "opt_out"


class ExtractedDetails(BaseModel):
    """Never fabricate missing details; use null and mark ambiguity."""
    appliance_problem: str | None = None
    landmark: str | None = None
    preferred_slot: Literal["09:00", "11:00", "14:00", "16:00"] | None = None
    intent: Literal["confirm", "cancel", "reschedule", "opt_out", "unclear"] = "unclear"
    urgent: bool = False
    ambiguous_time: bool = False
    question: str | None = None
    language: Literal["hi", "en", "mixed"] = "en"


class Visit(BaseModel):
    visit_id: str
    customer_id: str
    customer_name: str
    technician_id: str
    slot: str
    appliance: str


class CallInput(BaseModel):
    choice: str | None = None
    response: str = ""
    case: int | None = None
    suppressed: bool = False


class Outcome(BaseModel):
    visit_id: str
    customer_id: str
    decision: Decision
    reason: str
    technician_id: str | None = None
    slot: str | None = None
    human_handoff: bool = False
    opted_out: bool = False
    faq_answer: str | None = None


class AgentState(TypedDict):
    visit: dict
    call: dict
    call_choice: NotRequired[str]
    messages: NotRequired[list[dict]]
    details: NotRequired[dict]
    extraction_mode: NotRequired[str]
    extraction_error: NotRequired[str]
    faq: NotRequired[dict]
    outcome: NotRequired[dict]
    route: NotRequired[list[str]]
