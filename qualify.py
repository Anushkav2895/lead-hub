import re

SPAM = r"\b(casino|lottery|crypto|backlinks|click here|guest post)\b"
JOB = r"\b(resumes?|cv|internships?|interns?|vacanc(y|ies)|freshers?|jobs?|are you hiring)\b"
SERVICES = {
    "Automation": r"\b(automate|automation|workflow)\b",
    "AI": r"\b(ai|chatbot|machine learning)\b",
    "Website": r"\b(website|web app|portal)\b",
    "Mobile app": r"\b(android|ios|mobile app)\b",
}


def qualify(company: str, phone: str, message: str) -> dict:
    """Classify a lead and score it, with a written reason for each point."""
    text = message.lower()
    for category, pattern in (("spam", SPAM), ("job seeker", JOB)):
        found = re.search(pattern, text)
        if found:
            return {"category": category, "service": "None", "score": 0,
                    "reasons": f"Message mentions '{found.group()}'."}

    service = next((name for name, pattern in SERVICES.items()
                    if re.search(pattern, text)), "Unknown")
    score, reasons = 20, ["Genuine enquiry (+20)"]
    checks = (
        (service != "Unknown", 30, f"Matches service: {service}"),
        (re.search(r"\b(budget|lakh|quote|price)\b", text), 20,
         "Mentions budget or pricing"),
        (company, 15, "Company given"),
        (phone, 15, "Phone given"),
    )
    for passed, points, label in checks:
        if passed:
            score += points
            reasons.append(f"{label} (+{points})")
    return {"category": "buyer", "service": service, "score": score,
            "reasons": "; ".join(reasons)}
