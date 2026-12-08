from app.services.classifier import classify_requirements


def generate_clarification_questions(client_request):

    analysis = classify_requirements(client_request)

    questions = []

    # Questions for missing information
    missing_questions = {
        "Budget": "What is your expected project budget?",
        "Deadline": "What is your preferred project deadline?",
        "Number of pages": "How many pages do you need?",
        "Target audience": "Who is the target audience for this project?",
        "Design preferences": "What design style or colour theme do you prefer?"
    }

    for field in analysis["missing"]:
        if field in missing_questions:
            questions.append({
                "category": "Missing Information",
                "topic": field,
                "question": missing_questions[field]
            })

    # Questions for unclear information
    for item in analysis["unclear"]:
        questions.append({
            "category": "Unclear Requirement",
            "topic": item["phrase"],
            "question": item["suggested_question"]
        })

    return {
        "total_questions": len(questions),
        "questions": questions
    }