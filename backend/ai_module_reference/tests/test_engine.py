from briefready_ai.engine import analyze_request


def test_confirmed_items_have_exact_quotes():
    text = "Build a website with a services section and a contact form."
    result = analyze_request(text)
    assert result["confirmed"]
    for item in result["confirmed"]:
        assert item["source_quote"]
        assert item["source_quote"] in text


def test_vague_terms_are_unclear_not_confirmed():
    text = "Build a modern website quickly."
    result = analyze_request(text)
    assert result["unclear"]
    assert not any("modern" in item["text"].lower() for item in result["confirmed"])
    assert not any("quickly" in item["text"].lower() for item in result["confirmed"])


def test_missing_fields_are_visible():
    result = analyze_request("Create a landing page.")
    missing_text = {item["text"] for item in result["missing"]}
    assert "Budget" in missing_text
    assert "Deadline / delivery date" in missing_text


def test_brief_does_not_invent_missing_details():
    result = analyze_request("Build a website for our business.")
    brief_text = " ".join(result["brief"]["deliverables"])
    assert "₹" not in brief_text
    assert result["brief"]["unresolved_fields"]


def test_worked_example_keeps_concrete_items_despite_vague_modifiers():
    text = "Hey, can you build us a quick website? Nothing fancy, just something modern that shows our services and lets people contact us. Should be quick, right?"
    result = analyze_request(text)
    confirmed = " ".join(item["text"].lower() for item in result["confirmed"])
    assert "website" in confirmed
    assert "services" in confirmed
    assert "contact" in confirmed
    assert result["unclear"]
    assert all(item["source_quote"] in text for item in result["confirmed"])
