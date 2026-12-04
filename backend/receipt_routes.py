
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from pathlib import Path
from uuid import uuid4

from .database import db
from .models import Receipt
from .receipt_verification import verify_receipt

from ai.receipt_scanner import scan_receipt


receipt_bp = Blueprint("receipt", __name__)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@receipt_bp.route("/upload-receipt", methods=["POST"])
@login_required
def upload_receipt():

    # 1. Check whether a file was selected
    if "receipt" not in request.files:
        return jsonify({
            "error": "No receipt selected"
        }), 400

    file = request.files["receipt"]

    if file.filename == "":
        return jsonify({
            "error": "Please select a receipt"
        }), 400

    # 2. Validate file extension
    if not allowed_file(file.filename):
        return jsonify({
            "error": "Only PNG, JPG, JPEG and PDF files are allowed"
        }), 400

    original_name = secure_filename(file.filename)
    extension = original_name.rsplit(".", 1)[1].lower()

    unique_name = f"{uuid4().hex}.{extension}"

    upload_folder = Path(current_app.config["UPLOAD_FOLDER"])
    upload_folder.mkdir(parents=True, exist_ok=True)

    file_path = upload_folder / unique_name

    try:
        # 3. Save uploaded receipt
        file.save(file_path)

        # 4. Run OCR scanning
        try:
            scan_result = scan_receipt(file_path)
            receipt_status = scan_result["status"]

        except Exception:
            current_app.logger.exception(
                "Receipt OCR scanning failed"
            )

            scan_result = {
                "merchant": None,
                "date": None,
                "total_amount": None,
                "tax_amount": None,
                "raw_text": ""
            }

            receipt_status = "OCR Failed"

        # 5. Create receipt database record
        receipt = Receipt(
            user_id=current_user.id,
            filename=unique_name,
            original_filename=original_name,
            merchant=scan_result.get("merchant"),
            receipt_date=scan_result.get("date"),
            total_amount=scan_result.get("total_amount"),
            tax_amount=scan_result.get("tax_amount"),
            ocr_text=scan_result.get("raw_text", ""),
            status=receipt_status
        )

        db.session.add(receipt)
        db.session.flush()

        # 6. Verify receipt
        verification_result = verify_receipt(receipt)

        # 7. Update verification status
        receipt.status = verification_result["verification_status"]

        db.session.commit()

        # 8. Return results to frontend
        return jsonify({
            "message": "Receipt uploaded successfully",
            "receipt_id": receipt.id,
            "filename": original_name,
            "status": receipt.status,

            "verification": verification_result,

            "scanned_data": {
                "merchant": receipt.merchant,
                "date": receipt.receipt_date,
                "total_amount": receipt.total_amount,
                "tax_amount": receipt.tax_amount
            }
        }), 201

    except Exception:
        db.session.rollback()

        if file_path.exists():
            file_path.unlink()

        current_app.logger.exception(
            "Receipt upload failed"
        )

        return jsonify({
            "error": "Receipt upload failed"
        }), 500
    
@receipt_bp.route("/review-receipt/<int:receipt_id>", methods=["POST"])
@login_required
def review_receipt(receipt_id):

    # Only managers and admins can review receipts
    if current_user.role.lower() not in ["manager", "admin"]:
        return jsonify({
            "error": "You are not authorized to review receipts"
        }), 403

    receipt = db.session.get(Receipt, receipt_id)

    if receipt is None:
        return jsonify({
            "error": "Receipt not found"
        }), 404

    data = request.get_json(silent=True) or {}
    action = data.get("action", "").lower()

    if action not in ["approve", "reject"]:
        return jsonify({
            "error": "Action must be approve or reject"
        }), 400

    if action == "approve":
        receipt.status = "Approved"
    else:
        receipt.status = "Rejected"

    try:
        db.session.commit()

        return jsonify({
            "message": f"Receipt {action}d successfully",
            "receipt_id": receipt.id,
            "status": receipt.status
        }), 200

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Receipt review failed")

        return jsonify({
            "error": "Could not update receipt status"
        }), 500
    
@receipt_bp.route("/manager/receipts", methods=["GET"])
@login_required
def get_manager_receipts():

    if current_user.role.lower() not in ["manager", "admin"]:
        return jsonify({
            "error": "Unauthorized access"
        }), 403

    receipts = Receipt.query.order_by(
        Receipt.created_at.desc()
    ).all()

    receipt_list = []

    for receipt in receipts:
        receipt_list.append({
            "id": receipt.id,
            "employee_id": receipt.user_id,
            "filename": receipt.original_filename,
            "merchant": receipt.merchant,
            "date": receipt.receipt_date,
            "amount": receipt.total_amount,
            "tax": receipt.tax_amount,
            "status": receipt.status
        })

    return jsonify({
        "receipts": receipt_list
    }), 200


