from app.services.classifier import classify_requirements
from app.services.extractor import extract_project_details
from app.services.deliverables import generate_deliverables


def generate_project_brief(client_request):

    analysis = classify_requirements(client_request)
    details = extract_project_details(client_request)
    deliverables_result = generate_deliverables(client_request)

    text = client_request.lower()

    if "e-commerce" in text or "ecommerce" in text or "online store" in text:
        project_title = "E-Commerce Website Project"
        project_type = "an e-commerce website"

    elif "portfolio" in text:
        project_title = "Portfolio Website Project"
        project_type = "a portfolio website"

    elif "business website" in text:
        project_title = "Business Website Project"
        project_type = "a business website"

    elif any(
        item["requirement"] == "Build a website"
        for item in analysis["confirmed"]
    ):
        project_title = "Website Project"
        project_type = "a website"

    else:
        project_title = "Project Brief"
        project_type = "the requested project"

    objectives = [
        item["requirement"]
        for item in analysis["confirmed"]
    ]

    overview = (
        f"This project involves developing {project_type}. "
        f"It contains {len(analysis['confirmed'])} confirmed requirements "
        f"and {deliverables_result['total_deliverables']} identified deliverables."
    )

    brief = {
        "project_title": project_title,
        "project_overview": overview,
        "original_client_request": client_request,
        "project_objectives": objectives,
        "confirmed_requirements": analysis["confirmed"],
        "excluded_requirements": analysis["excluded"],
        "unclear_requirements": analysis["unclear"],
        "missing_information": analysis["missing"],

        "project_details": {
            "budget": details["budget"],
            "deadline": details["deadline"],
            "number_of_pages": details["pages"],
            "design_preferences": details["design"],
            "target_audience": details["target_audience"]
        },

        "deliverables": deliverables_result["deliverables"]
    }

    return brief