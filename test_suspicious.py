
from ai.suspicious_expense_detector import detect_suspicious_expense

result = detect_suspicious_expense(
    amount=60000,
    merchant="ABC Electronics",
    description="Purchase of office equipment"
)

print("\nExpense Analysis Result:")
print(result)
