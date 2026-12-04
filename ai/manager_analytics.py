
def generate_manager_analytics(expenses):
    total_expenses = len(expenses)
    total_spending = 0

    approved = 0
    pending = 0
    rejected = 0
    policy_review = 0

    for expense in expenses:
        amount = float(expense.amount or 0)
        total_spending += amount

        status = (expense.status or "").lower()

        if status == "approved":
            approved += 1
        elif status == "pending":
            pending += 1
        elif status == "rejected":
            rejected += 1

        # Identify expenses that exceed the known category limit.
        category_limits = {
            "food": 2000,
            "travel": 10000,
            "accommodation": 5000,
            "office supplies": 5000,
            "communication": 3000
        }

        category = (expense.category or "").lower()

        if category in category_limits:
            if amount > category_limits[category]:
                policy_review += 1

    return {
        "total_expenses": total_expenses,
        "total_spending": round(total_spending, 2),
        "approved": approved,
        "pending": pending,
        "rejected": rejected,
        "policy_review": policy_review
    }
