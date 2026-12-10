from typing import List, TypedDict


class ResearchState(TypedDict):
    topic: str
    sub_questions: List[str]
    pending_questions: List[str]   # jin par research abhi baqi hai
    research_notes: List[dict]     # [{question, notes, sources}]
    critique: str
    iteration: int                 # critic ne kitni dafa dobara research bheji
    draft_report: str
    human_feedback: str
    approved: bool
    final_report: str
    pdf_path: str
    md_path: str
