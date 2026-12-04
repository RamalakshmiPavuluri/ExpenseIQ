
from datetime import datetime
from collections import defaultdict
from statistics import mean


def predict_future_expenses(expenses):
    """
    Predict next month's expenses using historical monthly spending.

    Expenses should contain:
    - amount
    - created_at
    """

    monthly_totals = defaultdict(float)

    for expense in expenses:

        amount = float(expense.amount or 0)
        created_at = expense.created_at

        if not created_at:
            continue

        month_key = created_at.strftime("%Y-%m")
        monthly_totals[month_key] += amount

    if not monthly_totals:
        return {
            "predicted_amount": 0,
            "average_monthly_spending": 0,
            "trend": "Insufficient Data",
            "months_analyzed": 0,
            "message": "No expense history available for prediction."
        }

    sorted_months = sorted(monthly_totals.keys())

    monthly_values = [
        monthly_totals[month]
        for month in sorted_months
    ]

    average_spending = mean(monthly_values)

    if len(monthly_values) >= 2:

        previous = monthly_values[-2]
        latest = monthly_values[-1]

        if latest > previous:
            trend = "Increasing"

        elif latest < previous:
            trend = "Decreasing"

        else:
            trend = "Stable"

        # Weighted prediction: recent month receives more importance
        predicted_amount = (
            latest * 0.6 +
            average_spending * 0.4
        )

    else:

        trend = "Insufficient Data"
        predicted_amount = average_spending

    return {
        "predicted_amount": round(predicted_amount, 2),
        "average_monthly_spending": round(average_spending, 2),
        "trend": trend,
        "months_analyzed": len(monthly_values),
        "message": (
            "Estimated spending for next month: ₹"
            + str(round(predicted_amount, 2))
        )
    }
