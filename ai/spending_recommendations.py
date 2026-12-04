
from collections import defaultdict


def generate_spending_recommendations(expenses):
    category_totals = defaultdict(float)
    recommendations = []

    for expense in expenses:
        category = expense.category or "Other"
        amount = float(expense.amount or 0)
        category_totals[category] += amount

    if not category_totals:
        return [
            "Submit expenses to receive personalized spending recommendations."
        ]

    total_spending = sum(category_totals.values())

    for category, amount in category_totals.items():

        percentage = (amount / total_spending) * 100

        if category == "Food" and percentage >= 25:
            recommendations.append(
                "Food spending is high. Consider setting meal budgets "
                "and choosing cost-effective restaurants."
            )

        elif category == "Travel" and percentage >= 30:
            recommendations.append(
                "Travel spending is high. Consider advance bookings "
                "and comparing transport options."
            )

        elif category == "Accommodation" and percentage >= 30:
            recommendations.append(
                "Accommodation costs are high. Compare hotel prices "
                "and use company-approved accommodation."
            )

        elif category == "Office Supplies" and percentage >= 20:
            recommendations.append(
                "Office supply spending is significant. "
                "Consider bulk purchasing and inventory tracking."
            )

    if not recommendations:
        recommendations.append(
            "Your spending is distributed across categories. "
            "Continue monitoring expenses and follow company budgets."
        )

    highest_category = max(
        category_totals,
        key=category_totals.get
    )

    recommendations.append(
        f"Review {highest_category}, your highest spending category, "
        "for possible savings."
    )

    return recommendations
