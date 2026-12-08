import re


def generate_deliverables(client_request):

    text = client_request.lower()

    deliverable_rules = {

        "Website development": [
            "build a website",
            "create a website",
            "develop a website",
            "website development",
            "build us a website",
            "e-commerce website",
            "ecommerce website",
            "online store"
        ],

        "Home page": [
            "home page",
            "homepage"
        ],

        "About page": [
            "about page"
        ],

        "Contact page": [
            "contact page"
        ],

        "Contact form": [
            "contact form"
        ],

        "Login system": [
            "login page",
            "user login",
            "login system",
            "sign in",
            "user authentication"
        ],

        "Registration system": [
            "registration page",
            "signup page",
            "sign up page",
            "user registration"
        ],

        "Shopping cart": [
            "shopping cart",
            "add to cart",
            "cart feature"
        ],

        "Payment integration": [
            "payment integration",
            "payment gateway",
            "online payment",
            "online payments"
        ],

        "Product search": [
            "product search",
            "search products",
            "search feature"
        ],

        "Product management": [
            "product management",
            "manage products"
        ],

        "Admin dashboard": [
            "admin dashboard",
            "admin panel"
        ],

        "Database integration": [
            "database integration",
            "connect database"
        ],

        "Mobile responsive design": [
            "responsive",
            "mobile friendly",
            "mobile-friendly"
        ]
    }

    deliverables = []

    for deliverable, keywords in deliverable_rules.items():

        for keyword in keywords:

            match = re.search(
                r"(?<!\w)" + re.escape(keyword) + r"(?!\w)",
                text
            )

            if match:

                deliverables.append({
                    "deliverable": deliverable,
                    "status": "Pending",
                    "evidence": client_request[
                        match.start():match.end()
                    ]
                })

                break

    # Extract explicitly requested page count

    page_match = re.search(
        r"\b\d+\s*(?:web\s*pages|webpages|pages)\b",
        client_request,
        re.IGNORECASE
    )

    if page_match:

        deliverables.append({
            "deliverable": "Website pages",
            "status": "Pending",
            "evidence": page_match.group()
        })

    return {
        "total_deliverables": len(deliverables),
        "deliverables": deliverables
    }


# Testing

if __name__ == "__main__":

    request = """
    Create an e-commerce website with 6 pages,
    a shopping cart, user login, online payment integration,
    a product search feature, and a responsive blue and white design.
    """

    result = generate_deliverables(request)

    print("\nGenerated Deliverables:")

    for item in result["deliverables"]:
        print(item)
    
    print("\nTotal:", result["total_deliverables"])
