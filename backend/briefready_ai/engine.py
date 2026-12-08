"""Deterministic, quote-grounded BriefReady analysis.

The engine intentionally prefers an unresolved item over an unsupported claim.
It uses lightweight English heuristics for the Round 2 prototype and does not
send client text to an external service.
"""
from __future__ import annotations

import re
from .schemas import (
    AnalysisResponse, ClientQuestion, EditableBrief, EvidenceItem,
    ChecklistItem,
)

VAGUE_TERMS = {
    "modern": "What visual style, references, or brand guidelines define 'modern'?",
    "simple": "What should 'simple' mean in terms of pages, features, and user actions?",
    "quick": "What deadline or delivery date should replace 'quick'?",
    "quickly": "What deadline or delivery date should replace 'quickly'?",
    "asap": "What exact date and time are required?",
    "soon": "What date should 'soon' refer to?",
    "nothing fancy": "Which design elements or functionality are in scope, and what is explicitly out of scope?",
    "a few": "How many items or pages does 'a few' mean?",
    "user-friendly": "Which user tasks and usability expectations define 'user-friendly'?",
    "intuitive": "What user actions should feel intuitive, and for which audience?",
    "basic": "Which exact features are included in 'basic'?",
    "robust": "Which reliability, security, or performance expectations define 'robust'?",
}

MISSING_FIELDS = [
    ("Number of pages / screens", r"\b(\d+\s+)?(pages?|screens?|views?)\b"),
    ("Deadline / delivery date", r"\b(by|before|deadline|due|deliver|delivery date|on or before)\b"),
    ("Budget", r"\b(budget|₹|inr|usd|\$|cost|price|quote)\b"),
    ("Revision limit", r"\b(revision|revisions|rounds? of changes|amendments?)\b"),
    ("Content ownership", r"\b(content|copy|text|images|photos|assets)\b"),
    ("Target audience", r"\b(audience|customers?|users?|visitors?|demographic)\b"),
    ("Hosting / deployment", r"\b(hosting|domain|deploy|deployment|server|publish|go live)\b"),
    ("Approval / definition of done", r"\b(acceptance criteria|approved|sign[- ]?off|definition of done|done when)\b"),
]

CONCRETE_FEATURES = [
    (re.compile(r"\bwebsite\b", re.I), "Website"),
    (re.compile(r"\bservices\b", re.I), "Services information/section"),
    (re.compile(r"\bcontact(?:\s+(?:form|information|info|details))?\b", re.I), "Contact functionality or information"),
    (re.compile(r"\bbooking\b", re.I), "Booking functionality"),
    (re.compile(r"\bpayments?\b", re.I), "Payment functionality"),
    (re.compile(r"\blog[ -]?in\b", re.I), "Login functionality"),
    (re.compile(r"\bdashboard\b", re.I), "Dashboard"),
    (re.compile(r"\blanding page\b", re.I), "Landing page"),
]

ACTION_RE = re.compile(
    r"\b(build|create|develop|design|make|implement|include|provide|deliver|show|shows|let|lets|"
    r"add|integrate|set up|setup|website|web app|mobile app|landing page|"
    r"dashboard|contact form|booking|payment|login|services section)\b",
    re.I,
)


def _sentences(text: str) -> list[str]:
    # Keep the original sentence text intact so evidence can be quoted exactly.
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _has_vague_term(sentence: str) -> list[str]:
    low = sentence.lower()
    return [term for term in VAGUE_TERMS if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", low)]


def _clean_sentence(sentence: str) -> str:
    return re.sub(r"\s+", " ", sentence).strip()


def analyze_request(request_text: str) -> dict:
    """Analyze one raw request and return a JSON-serializable response."""
    original = request_text.strip()
    sentences = _sentences(original)

    confirmed: list[dict] = []
    unclear: list[dict] = []
    missing: list[dict] = []
    deliverables: list[str] = []
    seen_confirmed = set()

    # A sentence with a concrete action/object is confirmed only with its exact
    # original sentence as evidence. Vague wording is separately flagged.
    for sentence in sentences:
        vague = _has_vague_term(sentence)
        has_action = bool(ACTION_RE.search(sentence))
        if has_action:
            # Extract concrete nouns/features even when the same sentence also
            # contains vague adjectives. The quote remains the exact source sentence.
            candidates = []
            if not vague:
                candidates.append(_clean_sentence(sentence))
            else:
                for pattern, label in CONCRETE_FEATURES:
                    if pattern.search(sentence):
                        candidates.append(label)
            for item in candidates:
                key = item.casefold()
                if key not in seen_confirmed:
                    confirmed.append({
                        "text": item,
                        "status": "confirmed",
                        "source_quote": sentence,
                        "reason": "This requirement is explicitly supported by the quoted client wording.",
                    })
                    seen_confirmed.add(key)
                    deliverables.append(item.rstrip(".!?"))
        if vague:
            for term in vague:
                phrase = next((m.group(0) for m in re.finditer(re.escape(term), sentence, re.I)), term)
                unclear.append({
                    "text": f"'{phrase}' is ambiguous and needs a shared definition.",
                    "status": "unclear",
                    "source_quote": sentence,
                    "reason": f"The request uses the vague term '{phrase}' without measurable detail.",
                })

    low_original = original.lower()
    unresolved_fields = []
    for field, pattern in MISSING_FIELDS:
        if not re.search(pattern, low_original, re.I):
            unresolved_fields.append(field)
            missing.append({
                "text": field,
                "status": "missing",
                "source_quote": None,
                "reason": "The request does not provide this information.",
            })

    # If the request is very short or contains no actionable statement, avoid
    # inventing a deliverable; keep the absence visible.
    if not confirmed:
        missing.append({
            "text": "Specific project deliverables and features",
            "status": "missing",
            "source_quote": None,
            "reason": "No concrete deliverable could be safely extracted from the request.",
        })
        unresolved_fields.append("Specific project deliverables and features")

    # Prioritised questions: resolve scope and timing before lower-risk details.
    question_map = {
        "Number of pages / screens": ("high", "How many pages or screens are required?"),
        "Deadline / delivery date": ("high", "What is the exact deadline or target delivery date?"),
        "Budget": ("high", "What budget or budget range has been approved?"),
        "Specific project deliverables and features": ("high", "Which exact pages, features, and user actions must be delivered?"),
        "Target audience": ("medium", "Who is the target audience for this project?"),
        "Content ownership": ("medium", "Who will provide the text, images, and other content?"),
        "Hosting / deployment": ("medium", "Who will provide the domain and hosting, and is deployment included?"),
        "Revision limit": ("medium", "How many revision rounds are included?"),
        "Approval / definition of done": ("medium", "What criteria will be used to approve the completed work?"),
    }
    questions = []
    for field in unresolved_fields:
        if field in question_map:
            priority, question = question_map[field]
            questions.append({
                "priority": priority,
                "question": question,
                "relates_to": field,
            })
    for item in unclear:
        quote = item["source_quote"] or ""
        terms = _has_vague_term(quote)
        for term in terms:
            q = VAGUE_TERMS[term]
            if not any(x["question"] == q for x in questions):
                questions.append({
                    "priority": "high" if term in {"quick", "quickly", "asap", "soon"} else "medium",
                    "question": q,
                    "relates_to": f"Ambiguous wording: {term}",
                })

    priority_order = {"high": 0, "medium": 1, "low": 2}
    questions.sort(key=lambda q: priority_order[q["priority"]])
    questions = questions[:8]

    # Only confirmed, evidence-backed details enter the generated brief.
    project_overview = (
        "The client has requested: " + "; ".join(deliverables)
        if deliverables else
        "Project overview: To be confirmed with the client. No specific deliverable has been safely established."
    )
    checklist = [
        {"item": item, "status": "pending", "source_quote": item}
        for item in deliverables
    ]
    checklist.extend(
        {"item": f"Confirm: {field}", "status": "to_be_confirmed", "source_quote": None}
        for field in unresolved_fields
    )
    scope_notes = [x["text"] for x in confirmed]
    brief = {
        "project_overview": project_overview,
        "deliverables": deliverables,
        "scope_notes": scope_notes,
        "unresolved_fields": unresolved_fields,
        "definition_of_done": "To be confirmed with the client; no acceptance criteria were assumed.",
    }

    response = AnalysisResponse(
        original_request=original,
        confirmed=[EvidenceItem(**x) for x in confirmed],
        unclear=[EvidenceItem(**x) for x in unclear],
        missing=[EvidenceItem(**x) for x in missing],
        brief=EditableBrief(**brief),
        checklist=[ChecklistItem(**x) for x in checklist],
        questions=[ClientQuestion(**x) for x in questions],
        confidence_note=(
            "Prototype analysis uses English keyword and pattern rules. "
            "Confirmed items retain an exact source quotation; ambiguous or absent "
            "details remain unresolved. Review and edit before sharing with a client."
        ),
    )
    return response.model_dump()
