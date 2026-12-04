
from collections import defaultdict
from statistics import mean


def generate_financial_insights(expenses):
    total_spending = 0
    category_totals = defaultdict(float)
    status_counts = defaultdict(int)

    amounts = []

    for expense in expenses:
        amount = float(expense.amount or 0)

        total_spending += amount
        amounts.append(amount)

        category = expense.category or "Other"
        category_totals[category] += amount

        status = expense.status or "Pending"
        status_counts[status] += 1

    if not expenses:
        return {
            "total_spending": 0,
            "average_expense": 0,
            "highest_category": "No Data",
            "highest_category_amount": 0,
            "total_expenses": 0,
            "status_counts": {},
            "insights": ["No expense data available yet."]
        }

    highest_category = max(
        category_totals,
        key=category_totals.get
    )

    average_expense = mean(amounts)

    insights = []

    insights.append(
        f"Total recorded spending is ₹{total_spending:.2f}."
    )

    insights.append(
        f"{highest_category} is the highest spending category."
    )

    if average_expense > 10000:
        insights.append(
            "Average expense is high. Review large transactions."
        )

    if status_counts.get("Pending", 0) > 0:
        insights.append(
            f"{status_counts['Pending']} expenses are awaiting approval."
        )

    return {
        "total_spending": round(total_spending, 2),
        "average_expense": round(average_expense, 2),
        "highest_category": highest_category,
        "highest_category_amount": round(
            category_totals[highest_category], 2
        ),
        "total_expenses": len(expenses),
        "status_counts": dict(status_counts),
        "insights": insights
    }
