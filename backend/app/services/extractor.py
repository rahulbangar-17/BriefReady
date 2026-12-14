import re


# 1. Budget Extraction
def extract_budget(client_request):

    patterns = [
        r'₹\s*[\d,]+',
        r'rs\.?\s*[\d,]+',
        r'\$\s*[\d,]+',
        r'\b\d[\d,]*\s*(?:rupees|inr)\b'
    ]

    for pattern in patterns:
        match = re.search(pattern, client_request, re.IGNORECASE)

        if match:
            return match.group().rstrip(" ,.")

    return None


# 2. Deadline Extraction
def extract_deadline(client_request):

    patterns = [
        r'by tomorrow',
        r'by next week',
        r'within\s+\d+\s+(?:days?|weeks?|months?)',
        r'in\s+\d+\s+(?:days?|weeks?|months?)',
        r'deadline\s+is\s+\d+\s+(?:days?|weeks?|months?)',
        r'complete\s+(?:it\s+)?(?:within|in)\s+\d+\s+(?:days?|weeks?|months?)',
        r'by\s+\d{1,2}(?:st|nd|rd|th)?\s+\w+'
    ]

    for pattern in patterns:
        match = re.search(pattern, client_request, re.IGNORECASE)

        if match:
            return match.group()

    return None


# 3. Number of Pages Extraction
def extract_pages(client_request):

    patterns = [
        r'\b\d+\s*(?:web\s*pages|webpages|pages)\b',
        r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\s+pages\b'
    ]

    for pattern in patterns:
        match = re.search(pattern, client_request, re.IGNORECASE)

        if match:
            return match.group()

    return None


# 4. Design Preferences Extraction
def extract_design(client_request):

    text = client_request.lower()

    color_match = re.search(
        r'\b(?:blue|red|green|black|white|purple|pink|yellow|orange)'
        r'(?:\s+and\s+(?:blue|red|green|black|white|purple|pink|yellow|orange))*'
        r'\s+(?:colour|color)\s+(?:theme|design)\b'
        r'|\b(?:blue|red|green|black|white|purple|pink|yellow|orange)'
        r'(?:\s+and\s+(?:blue|red|green|black|white|purple|pink|yellow|orange))*'
        r'\s+design\b',
        text
    )

    if color_match:
        return color_match.group()

    design_keywords = [
        "dark theme",
        "light theme",
        "modern design",
        "minimal design",
        "simple design",
        "modern layout",
        "minimal layout",
        "simple layout",
        "responsive design"
    ]

    for keyword in design_keywords:
        if keyword in text:
            return keyword

    return None


# 5. Target Audience Extraction
def extract_target_audience(client_request):

    patterns = [
        r'for students',
        r'for children',
        r'for kids',
        r'for business owners',
        r'for working professionals',
        r'for customers',
        r'for women',
        r'for men',
        r'for teenagers',
        r'target audience is [^,.!?]+',
        r'intended for [^,.!?]+',
        r'designed for [^,.!?]+'
    ]

    for pattern in patterns:
        match = re.search(pattern, client_request, re.IGNORECASE)

        if match:
            return match.group().strip()

    return None


# 6. Combine All Extraction Functions
def extract_project_details(client_request):

    return {
        "budget": extract_budget(client_request),
        "deadline": extract_deadline(client_request),
        "pages": extract_pages(client_request),
        "design": extract_design(client_request),
        "target_audience": extract_target_audience(client_request)
    }


# Testing
if __name__ == "__main__":

    request = """
    Create an e-commerce website with 6 pages,
    a shopping cart, user login, online payment integration,
    a product search feature, and a responsive blue and white design.
    The budget is ₹30,000 and the deadline is 3 weeks.
    """

    print("\nExtracted Project Details:")
    print(extract_project_details(request))