"""Input-specific, evidence-grounded BriefReady analysis.

This prototype uses domain-aware English phrase rules (not a hosted LLM).
It extracts only features supported by the client's wording and keeps the
exact sentence as evidence. Extend FEATURE_RULES as new project domains arise.
"""
from __future__ import annotations

import re
from .schemas import AnalysisResponse, ClientQuestion, EditableBrief, EvidenceItem, ChecklistItem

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

# Each label is only emitted when one of its phrases occurs in the client's text.
FEATURE_RULES = [
    ("Customer accounts and registration", [r"\b(customer|user|patient)\s+(registration|account|sign[- ]?up)\b", r"\bcreate accounts?\b", r"\bregister(?:ation)?\b"]),
    ("Secure login and authentication", [r"\blog[- ]?in\b", r"\bsign in\b", r"\bauthentication\b", r"\botp\b", r"\bforgot[- ]password\b"]),
    ("Product catalogue and categories", [r"\bproduct (management|catalog(?:ue)?)\b", r"\bproduct categories\b", r"\b(grocery|product) categories\b", r"\bfruits\b", r"\bvegetables\b", r"\bdairy products\b"]),
    ("Product search and filtering", [r"\bsearch (for )?products\b", r"\bfilter (them|products)\b", r"\bsort products\b"]),
    ("Product details, pricing and stock", [r"\bproduct name\b", r"\bdiscounted price\b", r"\bstock quantity\b", r"\bproduct description\b", r"\bproduct image\b"]),
    ("Ratings and reviews", [r"\bratings? and reviews?\b", r"\bcustomer reviews?\b"]),
    ("Shopping cart", [r"\bshopping cart\b", r"\badd (products? )?to (the )?cart\b", r"\bchange quantities\b"]),
    ("Order placement and confirmation", [r"\bplace orders?\b", r"\border confirmation\b", r"\border management\b"]),
    ("Online payment integration", [r"\bpayment(s)?\b", r"\bupi\b", r"\bcredit and debit cards?\b", r"\bnet banking\b", r"\bcash on delivery\b"]),
    ("Delivery address and time slots", [r"\bdelivery address\b", r"\bdelivery slot\b", r"\bpreferred delivery\b"]),
    ("Delivery partner assignment", [r"\bdelivery partners?\b", r"\bassigned orders?\b"]),
    ("Live order tracking and status updates", [r"\btrack (their )?orders?\b", r"\border status\b", r"\bdispatched\b", r"\bdelivered\b"]),
    ("Admin dashboard", [r"\badmin(istrator)? dashboard\b", r"\bstore administrator\b"]),
    ("Inventory and product administration", [r"\bmanage (products|categories|stock|prices)\b", r"\binventory\b", r"\bstock\b"]),
    ("Sales and business analytics", [r"\bdaily sales\b", r"\bmonthly revenue\b", r"\bpopular products\b", r"\bsales reports?\b", r"\banalytics\b"]),
    ("Email and SMS notifications", [r"\bnotifications?\b", r"\bemail and sms\b", r"\bsms\b"]),
    ("Reports and downloadable exports", [r"\breports?\b", r"\bdownloadable\b", r"\bpdf or excel\b"]),
    ("Loyalty points and rewards", [r"\bloyalty points?\b", r"\bredeem\b", r"\brewards?\b"]),
    ("Multiple store branches", [r"\bmultiple (store )?branches\b", r"\bstore branches\b"]),
    # Healthcare-specific
    ("Patient registration and profiles", [r"\bpatients?\b.{0,35}\b(register|registration|profile|record|account)\b", r"\bpatient registration\b", r"\bpatient management\b"]),
    ("Doctor and staff management", [r"\bdoctors?\b", r"\bphysicians?\b", r"\bnurses?\b", r"\bmedical staff\b"]),
    ("Appointment scheduling", [r"\bappointments?\b", r"\bschedule (a )?visit\b", r"\bappointment booking\b"]),
    ("Electronic medical records", [r"\bmedical records?\b", r"\belectronic health records?\b", r"\bpatient records?\b", r"\bmedical history\b"]),
    ("Hospital departments and services", [r"\bhospital departments?\b", r"\bdepartments?\b", r"\bmedical services\b"]),
    ("Billing and insurance management", [r"\bbilling\b", r"\binsurance\b", r"\binvoices?\b"]),
    ("Pharmacy and medicine management", [r"\bpharmacy\b", r"\bmedicines?\b", r"\bprescriptions?\b"]),
    ("Laboratory and test management", [r"\blaboratory\b", r"\blab tests?\b", r"\bdiagnostic tests?\b"]),
    ("Bed and ward management", [r"\bbeds?\b", r"\bwards?\b", r"\badmissions?\b", r"\bdischarge\b"]),
    ("Role-based access control", [r"\brole[- ]based access\b", r"\buser roles?\b", r"\baccess permissions?\b"]),
    # General project features
    ("Responsive website or mobile-friendly interface", [r"\bwebsite\b", r"\bmobile[- ]friendly\b", r"\bmobile application\b", r"\bmobile app\b", r"\bdesktop\b", r"\btablet\b"]),
    ("Secure data handling", [r"\bsecure\b", r"\bdata (privacy|protection|security)\b", r"\bprotected\b"]),
    ("Project scalability", [r"\bscal(?:e|able|ability)\b", r"\bsimultaneously\b", r"\bexpand\b"]),
]

MISSING_FIELDS = [
    ("Budget", r"\b(budget|₹|inr|usd|\$|cost estimate|price range)\b"),
    ("Deadline / delivery date", r"\b(deadline|due date|by \w+|within \d+|delivery date|launch date)\b"),
    ("Expected user volume", r"\b(\d[\d,]*\s*(users|customers|patients|orders)|concurrent|simultaneously)\b"),
    ("Initial launch area / service coverage", r"\b(area|location|city|region|service area|delivery zone|branches?)\b"),
    ("Hosting and deployment plan", r"\b(hosting|domain|deploy|deployment|server|cloud|go live)\b"),
    ("Third-party integrations", r"\b(integrat(e|ion)|gateway|api|third[- ]party)\b"),
    ("Content and data ownership", r"\b(content|copy|text|images|photos|assets|data migration)\b"),
    ("Acceptance criteria and approval process", r"\b(acceptance criteria|approved|sign[- ]?off|definition of done)\b"),
    ("Maintenance and post-launch support", r"\b(maintenance|support|warranty|post[- ]launch)\b"),
    ("Revision limit", r"\b(revision|revisions|rounds? of changes)\b"),
]

def _sentences(text: str) -> list[str]:
    # Preserve bullet lines and sentence quotes as supplied.
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [re.sub(r"^\s*[-*•\d.)]+\s*", "", p).strip() for p in parts if p.strip()]

def _matches(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text, re.I) for p in patterns)

def analyze_request(request_text: str) -> dict:
    original = request_text.strip()
    if len(original) < 10:
        raise ValueError("Please provide a more detailed client request.")

    sentences = _sentences(original)
    confirmed: list[dict] = []
    unclear: list[dict] = []
    deliverables: list[str] = []
    seen: set[str] = set()

    for label, patterns in FEATURE_RULES:
        for sentence in sentences:
            if _matches(patterns, sentence):
                key = label.casefold()
                if key not in seen:
                    confirmed.append({
                        "text": label,
                        "status": "confirmed",
                        "source_quote": sentence,
                        "reason": "This feature is supported by the exact client wording shown as evidence.",
                    })
                    deliverables.append(label)
                    seen.add(key)
                break

    for sentence in sentences:
        low = sentence.lower()
        for term, question in VAGUE_TERMS.items():
            if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", low):
                unclear.append({
                    "text": f"'{term}' is ambiguous and needs a measurable definition.",
                    "status": "unclear",
                    "source_quote": sentence,
                    "reason": f"The client used the vague term '{term}' without defining it.",
                })

    unresolved = []
    missing = []
    for field, pattern in MISSING_FIELDS:
        if not re.search(pattern, original, re.I):
            unresolved.append(field)
            missing.append({
                "text": field, "status": "missing", "source_quote": None,
                "reason": "This information was not found in the submitted client request.",
            })

    if not confirmed:
        missing.insert(0, {
            "text": "Specific project features and deliverables",
            "status": "missing", "source_quote": None,
            "reason": "No supported feature could be extracted. Ask the client for concrete functionality.",
        })

    questions = []
    question_map = {
        "Budget": ("high", "What is the approved project budget or budget range?"),
        "Deadline / delivery date": ("high", "What is the target launch date or final delivery deadline?"),
        "Expected user volume": ("medium", "How many users and peak simultaneous users should the system support?"),
        "Initial launch area / service coverage": ("medium", "Which locations or service areas are included in the first release?"),
        "Hosting and deployment plan": ("medium", "Do you have a preferred hosting provider, domain, or deployment environment?"),
        "Third-party integrations": ("medium", "Which external services or providers must the application integrate with?"),
        "Content and data ownership": ("medium", "Who will supply and verify the content, images, and any existing data?"),
        "Acceptance criteria and approval process": ("medium", "What criteria will determine that the project is complete and accepted?"),
        "Maintenance and post-launch support": ("low", "What maintenance and support are expected after launch?"),
        "Revision limit": ("low", "How many rounds of revisions are included?"),
    }
    for field in unresolved:
        if field in question_map:
            priority, question = question_map[field]
            questions.append({"priority": priority, "question": question, "relates_to": field})
    for item in unclear:
        term = next((t for t in VAGUE_TERMS if t in item["text"]), None)
        if term:
            questions.append({
                "priority": "medium", "question": VAGUE_TERMS[term],
                "relates_to": f"Ambiguous wording: {term}",
            })
    order = {"high": 0, "medium": 1, "low": 2}
    questions.sort(key=lambda x: order[x["priority"]])

    domain = "project"
    lower = original.lower()
    if re.search(r"\b(grocery|groceries|vegetables|fruits|delivery partners|shopping cart)\b", lower):
        domain = "online grocery shopping and delivery"
    elif re.search(r"\b(hospital|patient|doctor|medical|nurse|clinic)\b", lower):
        domain = "hospital management"
    elif re.search(r"\b(school|student|teacher|classroom|course)\b", lower):
        domain = "education management"
    elif re.search(r"\b(restaurant|food delivery|menu|orders)\b", lower):
        domain = "food ordering and delivery"

    overview = (
        f"The client is requesting an {domain} solution. Explicitly identified features: "
        + (", ".join(deliverables) if deliverables else "specific features still need to be confirmed.")
    )
    brief = {
        "project_overview": overview,
        "deliverables": deliverables,
        "scope_notes": [x["text"] for x in confirmed],
        "unresolved_fields": unresolved,
        "definition_of_done": "To be agreed with the client using measurable acceptance criteria.",
    }
    checklist = [{"item": x, "status": "pending", "source_quote": next((c["source_quote"] for c in confirmed if c["text"] == x), None)} for x in deliverables]
    checklist += [{"item": f"Confirm: {x}", "status": "to_be_confirmed", "source_quote": None} for x in unresolved]

    response = AnalysisResponse(
        original_request=original,
        confirmed=[EvidenceItem(**x) for x in confirmed],
        unclear=[EvidenceItem(**x) for x in unclear],
        missing=[EvidenceItem(**x) for x in missing],
        brief=EditableBrief(**brief),
        checklist=[ChecklistItem(**x) for x in checklist],
        questions=[ClientQuestion(**x) for x in questions[:10]],
        confidence_note=(
            "This prototype uses domain-aware English phrase rules, not a hosted LLM. "
            "Confirmed features are linked to exact source wording; missing details remain unresolved. "
            "Review the result with the client before treating it as final."
        ),
    )
    return response.model_dump()
