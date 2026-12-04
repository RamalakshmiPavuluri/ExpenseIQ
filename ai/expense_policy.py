
def validate_expense_policy(amount, category, merchant, description):
    issues = []

    limits = {
        "Food": 2000,
        "Travel": 10000,
        "Accommodation": 5000,
        "Office Supplies": 5000,
        "Communication": 3000
    }

    if not merchant or not merchant.strip():
        issues.append("Merchant name is missing")

    if not description or not description.strip():
        issues.append("Expense description is missing")

    limit = limits.get(category)

    if limit is not None and amount > limit:
        issues.append(
            f"{category} expense exceeds company limit of Rs. {limit}"
        )

    return {
        "is_compliant": len(issues) == 0,
        "issues": issues,
        "status": "Compliant" if not issues else "Needs Review"
    }
