
def categorize_expense(description, merchant=""):
    text = f"{description} {merchant}".lower()

    categories = {
        "Travel": ["flight", "train", "bus", "taxi", "uber", "fuel", "travel"],
        "Food": ["restaurant", "food", "lunch", "dinner", "coffee", "swiggy", "zomato"],
        "Accommodation": ["hotel", "room", "stay", "lodging"],
        "Office Supplies": ["stationery", "pen", "paper", "printer", "office"],
        "Communication": ["internet", "mobile", "recharge", "telephone"],
    }

    for category, keywords in categories.items():
        if any(word in text for word in keywords):
            return category

    return "Other"
