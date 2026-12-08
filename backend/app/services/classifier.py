import re

from app.services.extractor import extract_project_details


def get_negative_evidence(text, position):

    sentence_start = max(
        text.rfind(".", 0, position),
        text.rfind(";", 0, position),
        text.rfind("?", 0, position),
        text.rfind("!", 0, position)
    ) + 1

    before_keyword = text[sentence_start:position]

    negative_pattern = (
        r"\b(?:don't|do not|doesn't|didn't|never|"
        r"no|without|exclude|avoid)\b"
        r"(?:\s+\w+){0,3}\s*$"
    )

    match = re.search(negative_pattern, before_keyword)

    if match:
        return sentence_start + match.start()

    return None


def classify_requirements(client_request):

    text = client_request.lower()

    confirmed = []
    excluded = []
    unclear = []
    missing = []

    confirmed_rules = {

        "Build a website": [
            "build us a website", "build a website",
            "create us a website", "create a website",
            "develop a website", "make a website",
            "i need a website", "need a website",
            "e-commerce website", "ecommerce website",
            "online store", "shopping website"
        ],

        "Include shopping cart": [
            "shopping cart", "add to cart", "cart feature"
        ],

        "Include user login": [
            "user login", "user authentication",
            "login system", "login page",
            "sign in", "user account"
        ],

        "Include payment integration": [
            "payment integration", "online payment",
            "payment gateway", "online payments"
        ],

        "Include product search": [
            "product search", "search products",
            "product searching", "search feature"
        ],

        "Make the website responsive": [
            "responsive",
            "mobile-friendly",
            "mobile friendly"
        ],

        "Show services": [
            "shows our services", "show our services",
            "display our services", "list our services",
            "services section"
        ],

        "Include contact information": [
            "contact information", "contact details",
            "contact info", "contact us"
        ]
    }

    for requirement, keywords in confirmed_rules.items():

        for keyword in keywords:

            match = re.search(
                r"(?<!\w)" + re.escape(keyword) + r"(?!\w)",
                text
            )

            if match:

                position = match.start()

                negative_start = get_negative_evidence(
                    text, position
                )

                if negative_start is not None:

                    evidence = client_request[
                        negative_start:match.end()
                    ].strip()

                    excluded.append({
                        "requirement": requirement,
                        "evidence": evidence
                    })

                else:

                    evidence = client_request[
                        position:match.end()
                    ]

                    confirmed.append({
                        "requirement": requirement,
                        "evidence": evidence
                    })

                break

    unclear_keywords = {

        "modern": {
            "reason": "Modern can refer to different design styles.",
            "question": "What kind of design style do you prefer?"
        },

        "nothing fancy": {
            "reason": "The expected design complexity is not clear.",
            "question": "Do you prefer a simple design or a detailed design?"
        },

        "quick": {
            "reason": "The expected completion time is not specified.",
            "question": "What is your expected deadline?"
        }
    }

    for keyword, details in unclear_keywords.items():

        if keyword in text:

            unclear.append({
                "phrase": keyword,
                "reason": details["reason"],
                "suggested_question": details["question"]
            })

    project_details = extract_project_details(client_request)

    field_mapping = {
        "budget": "Budget",
        "deadline": "Deadline",
        "pages": "Number of pages",
        "target_audience": "Target audience",
        "design": "Design preferences"
    }

    for key, field_name in field_mapping.items():

        if not project_details.get(key):
            missing.append(field_name)

    return {
        "confirmed": confirmed,
        "excluded": excluded,
        "unclear": unclear,
        "missing": missing
    }


if __name__ == "__main__":

    request = """
    Create an e-commerce website with 6 pages,
    a shopping cart, user login, online payment integration,
    product search and responsive design.
    """

    print(classify_requirements(request))