
from datetime import datetime

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)

from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash

from backend.database import db
from backend.models import (
    Expense,
    User,
    Department,
    DepartmentBudget,
    ApprovalHistory
)

# AI MODULES
from ai.suspicious_expense_detector import detect_suspicious_expense
from ai.expense_categorizer import categorize_expense
from ai.expense_policy import validate_expense_policy
from ai.expense_predictor import predict_future_expenses
from ai.financial_insights import generate_financial_insights
from ai.spending_recommendations import generate_spending_recommendations
from ai.manager_analytics import generate_manager_analytics

main = Blueprint("main", __name__)


# ==========================================
# HELPER - ROLE NORMALIZATION
# ==========================================

def get_user_role():
    return (current_user.role or "").strip().lower()


# ==========================================
# DASHBOARD REDIRECT
# ==========================================

def dashboard_redirect():

    role = get_user_role()

    if role == "admin":
        return redirect(url_for("main.admin"))

    if role == "manager":
        return redirect(url_for("main.manager"))

    if role == "employee":
        return redirect(url_for("main.employee"))

    abort(403)


# ==========================================
# HOME
# ==========================================

@main.route("/")
@login_required
def home():
    return dashboard_redirect()


# ==========================================
# EMPLOYEE DASHBOARD
# ==========================================

@main.route("/employee")
@login_required
def employee():

    if get_user_role() != "employee":
        abort(403)

    expenses = Expense.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Expense.created_at.desc()
    ).all()

    return render_template(
        "employee_dashboard.html",
        expenses=expenses
    )


# ==========================================
# EMPLOYEE - ADD EXPENSE WITH AI
# ==========================================

@main.route("/add-expense", methods=["POST"])
@login_required
def add_expense():

    print("Logged-in username:", current_user.username)
    print("Logged-in role:", repr(current_user.role))

    if get_user_role() != "employee":
        abort(403)

    try:
        amount = float(request.form.get("amount", 0))

        if amount <= 0:
            raise ValueError

    except (ValueError, TypeError):

        flash("Enter a valid amount.", "error")
        return redirect(url_for("main.employee"))

    merchant = request.form.get("merchant", "").strip()
    description = request.form.get("description", "").strip()

    if not merchant or not description:

        flash(
            "Merchant and description are required.",
            "error"
        )

        return redirect(url_for("main.employee"))

    # AI CATEGORY
    category = categorize_expense(
        description,
        merchant
    )

    # GEMINI SUSPICIOUS DETECTION
    risk_result = detect_suspicious_expense(
        amount,
        merchant,
        description
    )

    ai_explanation = risk_result.get(
        "ai_explanation",
        "AI explanation unavailable."
    )

    # COMPANY POLICY VALIDATION
    policy_result = validate_expense_policy(
        amount,
        category,
        merchant,
        description
    )

    # DUPLICATE DETECTION
    duplicate = Expense.query.filter(
        Expense.user_id == current_user.id,
        db.func.lower(Expense.merchant) == merchant.lower(),
        Expense.amount == amount
    ).first()

    is_duplicate = duplicate is not None

    # COLLECT ISSUES
    validation_issues = []

    if is_duplicate:
        validation_issues.append(
            f"Possible duplicate claim. Matches existing expense #{duplicate.id}."
        )

    is_suspicious = bool(
        risk_result.get("is_suspicious", False)
    )

    if is_suspicious:
        validation_issues.extend(
            risk_result.get("issues", [])
        )

    is_compliant = policy_result.get(
        "is_compliant",
        True
    )

    if not is_compliant:
        validation_issues.extend(
            policy_result.get("issues", [])
        )

    # RISK LEVEL
    risk_level = risk_result.get("risk_level", "Low")

    if is_duplicate:
        risk_level = "High"

    # VALIDATION STATUS
    validation_status = (
        "Flagged"
        if is_duplicate or is_suspicious or not is_compliant
        else "Passed"
    )

    validation_remarks = (
        "; ".join(validation_issues)
        if validation_issues
        else "No validation issues found."
    )

    # SAVE EXPENSE
    expense = Expense(
        merchant=merchant,
        amount=amount,
        category=category,
        description=description,
        status="Pending",
        user_id=current_user.id,
        validation_status=validation_status,
        is_duplicate=is_duplicate,
        is_suspicious=is_suspicious,
        risk_level=risk_level,
        validation_remarks=validation_remarks,
        ai_explanation=ai_explanation
    )

    db.session.add(expense)
    db.session.flush()

    # APPROVAL HISTORY
    history = ApprovalHistory(
        expense_id=expense.id,
        actor_id=current_user.id,
        action="Submitted",
        previous_status=None,
        new_status="Pending",
        remarks="Employee submitted the expense claim."
    )

    db.session.add(history)

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    if validation_issues:
        flash(
            "Claim flagged for review: " + validation_remarks,
            "warning"
        )
    else:
        flash("Claim validation passed.", "success")

    flash("Expense submitted successfully!", "success")

    return redirect(url_for("main.employee"))


# ==========================================
# MANAGER DASHBOARD
# ==========================================

@main.route("/manager")
@login_required
def manager():

    if get_user_role() != "manager":
        abort(403)

    expenses = Expense.query.order_by(
        Expense.created_at.desc()
    ).all()

    manager_analytics = generate_manager_analytics(expenses)
    financial_insights = generate_financial_insights(expenses)
    spending_recommendations = generate_spending_recommendations(expenses)
    expense_prediction = predict_future_expenses(expenses)

    return render_template(
        "manager_dashboard.html",
        expenses=expenses,
        manager_analytics=manager_analytics,
        financial_insights=financial_insights,
        spending_recommendations=spending_recommendations,
        expense_prediction=expense_prediction
    )


# ==========================================
# MANAGER - REVIEW EXPENSE
# ==========================================

@main.route("/review-expense/<int:expense_id>", methods=["POST"])
@login_required
def review_expense(expense_id):

    if get_user_role() != "manager":
        abort(403)

    expense = db.session.get(Expense, expense_id)

    if expense is None:
        abort(404)

    if expense.status != "Pending":
        flash("This expense has already been reviewed.", "warning")
        return redirect(url_for("main.manager"))

    action = request.form.get("action", "").strip().lower()
    remarks = request.form.get("remarks", "").strip()

    action_status = {
        "approve": "Approved",
        "reject": "Rejected",
        "return": "Returned"
    }

    if action not in action_status:
        abort(400)

    if action in ["reject", "return"] and not remarks:
        flash(
            "Remarks are required when rejecting or returning a claim.",
            "error"
        )
        return redirect(url_for("main.manager"))

    previous_status = expense.status
    new_status = action_status[action]

    expense.status = new_status
    expense.manager_remarks = remarks
    expense.reviewed_by_id = current_user.id
    expense.reviewed_at = datetime.utcnow()

    history = ApprovalHistory(
        expense_id=expense.id,
        actor_id=current_user.id,
        action=action.capitalize(),
        previous_status=previous_status,
        new_status=new_status,
        remarks=remarks
    )

    db.session.add(history)
    db.session.commit()

    flash(
        f"Expense {new_status.lower()} successfully!",
        "success"
    )

    return redirect(url_for("main.manager"))


# ==========================================
# APPROVAL HISTORY
# ==========================================

@main.route("/expense-history/<int:expense_id>")
@login_required
def expense_history(expense_id):

    expense = db.session.get(Expense, expense_id)

    if expense is None:
        abort(404)

    role = get_user_role()

    if role == "employee":

        if expense.user_id != current_user.id:
            abort(403)

    elif role not in ["manager", "admin"]:
        abort(403)

    history = ApprovalHistory.query.filter_by(
        expense_id=expense.id
    ).order_by(
        ApprovalHistory.created_at.asc()
    ).all()

    return render_template(
        "expense_history.html",
        expense=expense,
        history=history
    )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@main.route("/admin")
@login_required
def admin():

    if get_user_role() != "admin":
        abort(403)

    total_users = User.query.count()

    employee_count = User.query.filter_by(role="employee").count()
    manager_count = User.query.filter_by(role="manager").count()

    expenses = Expense.query.order_by(
        Expense.created_at.desc()
    ).all()

    total_expenses = len(expenses)

    pending_expenses = Expense.query.filter_by(status="Pending").count()
    approved_expenses = Expense.query.filter_by(status="Approved").count()
    rejected_expenses = Expense.query.filter_by(status="Rejected").count()

    total_amount = sum(
        float(exp.amount or 0)
        for exp in expenses
    )

    financial_insights = generate_financial_insights(expenses)
    spending_recommendations = generate_spending_recommendations(expenses)
    manager_analytics = generate_manager_analytics(expenses)
    expense_prediction = predict_future_expenses(expenses)

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        employee_count=employee_count,
        manager_count=manager_count,
        total_expenses=total_expenses,
        pending_expenses=pending_expenses,
        approved_expenses=approved_expenses,
        rejected_expenses=rejected_expenses,
        total_amount=total_amount,
        expenses=expenses,
        financial_insights=financial_insights,
        spending_recommendations=spending_recommendations,
        manager_analytics=manager_analytics,
        expense_prediction=expense_prediction
    )


# ==========================================
# ADMIN - MANAGE USERS
# ==========================================

@main.route("/manage-users")
@login_required
def manage_users():

    if get_user_role() != "admin":
        abort(403)

    users = User.query.order_by(User.id.asc()).all()
    departments = Department.query.order_by(Department.name.asc()).all()

    return render_template(
        "manage_users.html",
        users=users,
        departments=departments
    )


# ==========================================
# ADMIN - ADD USER
# ==========================================

@main.route("/add-user", methods=["POST"])
@login_required
def add_user():

    if get_user_role() != "admin":
        abort(403)

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    role = request.form.get("role", "").strip().lower()
    department_id = request.form.get("department_id", "").strip()

    if not username or not email or not password:
        flash("All fields are required.", "error")
        return redirect(url_for("main.manage_users"))

    if role not in ["employee", "manager"]:
        flash("Invalid role selected.", "error")
        return redirect(url_for("main.manage_users"))

    if len(password) < 8:
        flash("Password must contain at least 8 characters.", "error")
        return redirect(url_for("main.manage_users"))

    if User.query.filter_by(email=email).first():
        flash("Email already registered.", "error")
        return redirect(url_for("main.manage_users"))

    assigned_department = None

    if department_id and role == "employee":

        try:
            department_id = int(department_id)
        except ValueError:
            flash("Invalid department selected.", "error")
            return redirect(url_for("main.manage_users"))

        assigned_department = db.session.get(Department, department_id)

        if assigned_department is None:
            flash("Selected department does not exist.", "error")
            return redirect(url_for("main.manage_users"))

    new_user = User(
        username=username,
        email=email,
        password=generate_password_hash(password),
        role=role,
        department_id=(
            assigned_department.id
            if assigned_department else None
        )
    )

    db.session.add(new_user)
    db.session.commit()

    flash(f"{role.capitalize()} account created successfully!", "success")
    return redirect(url_for("main.manage_users"))


# ==========================================
# ADMIN - UPDATE USER ROLE
# ==========================================

@main.route("/update-role/<int:user_id>", methods=["POST"])
@login_required
def update_role(user_id):

    if get_user_role() != "admin":
        abort(403)

    user = db.session.get(User, user_id)

    if user is None:
        abort(404)

    new_role = request.form.get("role", "").strip().lower()

    if new_role not in ["admin", "manager", "employee"]:
        flash("Invalid role selected.", "error")
        return redirect(url_for("main.manage_users"))

    if user.id == current_user.id and new_role != "admin":
        flash("You cannot remove your own Admin role.", "error")
        return redirect(url_for("main.manage_users"))

    if user.role == "admin" and new_role != "admin":

        admin_count = User.query.filter_by(role="admin").count()

        if admin_count <= 1:
            flash("You cannot remove the last Admin account.", "error")
            return redirect(url_for("main.manage_users"))

    user.role = new_role
    db.session.commit()

    flash("User role updated successfully!", "success")
    return redirect(url_for("main.manage_users"))


# ==========================================
# ADMIN - DELETE USER
# ==========================================

@main.route("/delete-user/<int:user_id>", methods=["POST"])
@login_required
def delete_user(user_id):

    if get_user_role() != "admin":
        abort(403)

    user = db.session.get(User, user_id)

    if user is None:
        abort(404)

    if user.id == current_user.id:
        flash("You cannot delete your own account.", "error")
        return redirect(url_for("main.manage_users"))

    if user.role == "admin":

        admin_count = User.query.filter_by(role="admin").count()

        if admin_count <= 1:
            flash("You cannot delete the last Admin account.", "error")
            return redirect(url_for("main.manage_users"))

    Expense.query.filter_by(
        user_id=user.id
    ).update(
        {Expense.user_id: None}
    )

    db.session.delete(user)
    db.session.commit()

    flash("User deleted successfully!", "success")
    return redirect(url_for("main.manage_users"))


# ==========================================
# ADMIN - MANAGE DEPARTMENTS
# ==========================================

@main.route("/manage-departments")
@login_required
def manage_departments():

    if get_user_role() != "admin":
        abort(403)

    departments = Department.query.order_by(Department.name.asc()).all()

    return render_template(
        "manage_departments.html",
        departments=departments
    )


# ==========================================
# ADMIN - ADD DEPARTMENT
# ==========================================

@main.route("/add-department", methods=["POST"])
@login_required
def add_department():

    if get_user_role() != "admin":
        abort(403)

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    try:
        budget = float(request.form.get("budget", 0))

        if budget < 0:
            raise ValueError

    except (ValueError, TypeError):
        flash("Enter a valid department budget.", "error")
        return redirect(url_for("main.manage_departments"))

    if not name:
        flash("Department name is required.", "error")
        return redirect(url_for("main.manage_departments"))

    if Department.query.filter_by(name=name).first():
        flash("Department already exists.", "error")
        return redirect(url_for("main.manage_departments"))

    department = Department(
        name=name,
        description=description,
        budget=budget
    )

    db.session.add(department)
    db.session.commit()

    flash("Department created successfully!", "success")
    return redirect(url_for("main.manage_departments"))


# ==========================================
# ADMIN - UPDATE DEPARTMENT
# ==========================================

@main.route("/update-department/<int:department_id>", methods=["POST"])
@login_required
def update_department(department_id):

    if get_user_role() != "admin":
        abort(403)

    department = db.session.get(Department, department_id)

    if department is None:
        abort(404)

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    try:
        budget = float(request.form.get("budget", 0))

        if budget < 0:
            raise ValueError

    except (ValueError, TypeError):
        flash("Enter a valid budget.", "error")
        return redirect(url_for("main.manage_departments"))

    if not name:
        flash("Department name is required.", "error")
        return redirect(url_for("main.manage_departments"))

    duplicate = Department.query.filter(
        Department.name == name,
        Department.id != department_id
    ).first()

    if duplicate:
        flash("Another department already uses this name.", "error")
        return redirect(url_for("main.manage_departments"))

    department.name = name
    department.description = description
    department.budget = budget

    db.session.commit()

    flash("Department updated successfully!", "success")
    return redirect(url_for("main.manage_departments"))


# ==========================================
# ADMIN - DELETE DEPARTMENT
# ==========================================

@main.route("/delete-department/<int:department_id>", methods=["POST"])
@login_required
def delete_department(department_id):

    if get_user_role() != "admin":
        abort(403)

    department = db.session.get(Department, department_id)

    if department is None:
        abort(404)

    associated_budgets = DepartmentBudget.query.filter_by(
        department_id=department_id
    ).count()

    if associated_budgets > 0:
        flash("Cannot delete a department with budget records.", "error")
        return redirect(url_for("main.manage_departments"))

    assigned_users = User.query.filter_by(
        department_id=department_id
    ).count()

    if assigned_users > 0:
        flash("Reassign employees before deleting this department.", "error")
        return redirect(url_for("main.manage_departments"))

    db.session.delete(department)
    db.session.commit()

    flash("Department deleted successfully!", "success")
    return redirect(url_for("main.manage_departments"))


# ==========================================
# ADMIN - DEPARTMENT ASSIGNMENT
# ==========================================

@main.route("/update-department-assignment/<int:user_id>", methods=["POST"])
@login_required
def update_department_assignment(user_id):

    if get_user_role() != "admin":
        abort(403)

    user = db.session.get(User, user_id)

    if user is None:
        abort(404)

    if user.role != "employee":
        flash("Departments can only be assigned to employees.", "error")
        return redirect(url_for("main.manage_users"))

    try:
        department_id = int(
            request.form.get("department_id", "")
        )
    except (ValueError, TypeError):
        flash("Please select a valid department.", "error")
        return redirect(url_for("main.manage_users"))

    department = db.session.get(Department, department_id)

    if department is None:
        flash("Selected department does not exist.", "error")
        return redirect(url_for("main.manage_users"))

    user.department_id = department.id
    db.session.commit()

    flash("Employee department updated successfully!", "success")
    return redirect(url_for("main.manage_users"))


# ==========================================
# ADMIN - DEPARTMENT BUDGETS
# ==========================================

@main.route("/department-budgets")
@login_required
def department_budgets():

    if get_user_role() != "admin":
        abort(403)

    departments = Department.query.order_by(Department.name.asc()).all()

    budget_data = []

    for department in departments:

        employees = User.query.filter_by(
            department_id=department.id,
            role="employee"
        ).all()

        employee_ids = [employee.id for employee in employees]

        spent_amount = 0.0

        if employee_ids:

            approved_expenses = Expense.query.filter(
                Expense.user_id.in_(employee_ids),
                Expense.status == "Approved"
            ).all()

            spent_amount = sum(
                float(expense.amount or 0)
                for expense in approved_expenses
            )

        allocated_amount = float(department.budget or 0)

        remaining_amount = allocated_amount - spent_amount

        percentage_used = (
            (spent_amount / allocated_amount) * 100
            if allocated_amount > 0 else 0
        )

        budget_data.append({
            "department": department,
            "allocated": allocated_amount,
            "spent": spent_amount,
            "remaining": remaining_amount,
            "percentage": round(percentage_used, 2),
            "employee_count": len(employees),
            "exceeded": spent_amount > allocated_amount
        })

    return render_template(
        "department_budgets.html",
        budget_data=budget_data
    )


# ==========================================
# REIMBURSEMENT SETTLEMENT
# ==========================================

@main.route("/settle-expense/<int:expense_id>", methods=["POST"])
@login_required
def settle_expense(expense_id):

    if get_user_role() not in ["manager", "admin"]:
        abort(403)

    expense = db.session.get(Expense, expense_id)

    if expense is None:
        abort(404)

    if expense.status != "Approved":
        flash("Only approved expenses can be settled.", "warning")
        return dashboard_redirect()

    if expense.reimbursement_status == "Paid":
        flash("This expense has already been settled.", "warning")
        return dashboard_redirect()

    expense.reimbursement_status = "Paid"
    expense.payment_date = datetime.utcnow()

    db.session.commit()

    flash("Reimbursement settled successfully!", "success")
    return dashboard_redirect()
