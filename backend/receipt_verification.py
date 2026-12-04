
def verify_receipt(receipt):

    issues = []

    if not receipt.merchant:
        issues.append("Merchant name is missing")

    if not receipt.total_amount or receipt.total_amount <= 0:
        issues.append("Invalid or missing total amount")

    if not receipt.filename:
        issues.append("Receipt file is missing")

    if receipt.status == "OCR Failed":
        issues.append("Receipt scanning failed")

    return {
        "is_valid": len(issues) == 0,
        "issues": issues,
        "verification_status": (
            "Verified" if len(issues) == 0
            else "Needs Review"
        )
    }
