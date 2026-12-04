
from flask_login import UserMixin
from .database import db
from datetime import datetime


# ==========================================
# USER MODEL
# ==========================================

class User(UserMixin, db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="employee")

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("department.id"),
        nullable=True
    )

    expenses = db.relationship(
        "Expense",
        foreign_keys="Expense.user_id",
        back_populates="user"
    )


# ==========================================
# EXPENSE MODEL
# ==========================================

class Expense(db.Model):
    __tablename__ = "expense"

    id = db.Column(db.Integer, primary_key=True)

    merchant = db.Column(db.String(100))
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(100))
    description = db.Column(db.String(255))

    status = db.Column(db.String(50), default="Pending")

    # REIMBURSEMENT SETTLEMENT
    reimbursement_status = db.Column(
        db.String(50),
        default="Not Paid"
    )

    payment_date = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    # CLAIM VALIDATION
    validation_status = db.Column(
        db.String(50),
        default="Not Checked"
    )

    is_duplicate = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    is_suspicious = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    risk_level = db.Column(
        db.String(30),
        default="Low"
    )

    validation_remarks = db.Column(
        db.Text,
        nullable=True
    )

    # GEMINI AI EXPLANATION
    ai_explanation = db.Column(
        db.Text,
        nullable=True
    )

    # MANAGER REVIEW
    manager_remarks = db.Column(
        db.Text,
        nullable=True
    )

    reviewed_by_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    reviewed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # RELATIONSHIPS
    user = db.relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="expenses"
    )

    reviewed_by = db.relationship(
        "User",
        foreign_keys=[reviewed_by_id]
    )

    approval_history = db.relationship(
        "ApprovalHistory",
        back_populates="expense",
        cascade="all, delete-orphan",
        order_by="ApprovalHistory.created_at"
    )


# ==========================================
# APPROVAL HISTORY MODEL
# ==========================================

class ApprovalHistory(db.Model):
    __tablename__ = "approval_history"

    id = db.Column(db.Integer, primary_key=True)

    expense_id = db.Column(
        db.Integer,
        db.ForeignKey("expense.id"),
        nullable=False
    )

    actor_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    action = db.Column(
        db.String(50),
        nullable=False
    )

    previous_status = db.Column(db.String(50))
    new_status = db.Column(db.String(50))

    remarks = db.Column(db.Text, nullable=True)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    expense = db.relationship(
        "Expense",
        back_populates="approval_history"
    )

    actor = db.relationship("User")


# ==========================================
# DEPARTMENT MODEL
# ==========================================

class Department(db.Model):
    __tablename__ = "department"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    description = db.Column(db.String(255))

    budget = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# ==========================================
# DEPARTMENT BUDGET MODEL
# ==========================================

class DepartmentBudget(db.Model):
    __tablename__ = "department_budget"

    id = db.Column(db.Integer, primary_key=True)

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("department.id"),
        nullable=False
    )

    allocated_amount = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    spent_amount = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# ==========================================
# RECEIPT MODEL
# ==========================================

class Receipt(db.Model):
    __tablename__ = "receipts"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    merchant = db.Column(db.String(255))
    receipt_date = db.Column(db.String(50))
    total_amount = db.Column(db.Float)
    tax_amount = db.Column(db.Float)
    ocr_text = db.Column(db.Text)
    status = db.Column(db.String(50), default="Uploaded")

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )
