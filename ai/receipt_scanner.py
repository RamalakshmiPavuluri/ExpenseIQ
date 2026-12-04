
import re
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image


# Tesseract OCR configuration
TESSERACT_PATH = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_PATH)


def extract_text(file_path):
    """Extract text from an image or PDF."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError("Receipt file not found")

    extension = file_path.suffix.lower()

    if extension in [".jpg", ".jpeg", ".png"]:
        image = Image.open(file_path).convert("RGB")
        return pytesseract.image_to_string(image)

    elif extension == ".pdf":
        document = pymupdf.open(file_path)
        extracted_text = []

        try:
            for page in document:
                pixmap = page.get_pixmap(dpi=200)
                image = Image.frombytes(
                    "RGB",
                    [pixmap.width, pixmap.height],
                    pixmap.samples
                )

                extracted_text.append(
                    pytesseract.image_to_string(image)
                )
        finally:
            document.close()

        return "\n".join(extracted_text)

    else:
        raise ValueError("Unsupported receipt format")


def extract_amount(text, keywords):
    """Extract an amount following a keyword."""

    for keyword in keywords:
        pattern = (
            re.escape(keyword)
            + r"\s*[:\-]?\s*"
            + r"(?:INR|Rs\.?|₹)?\s*"
            + r"(\d+(?:,\d{3})*(?:\.\d{1,2})?)"
        )

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            return float(match.group(1).replace(",", ""))

    return None


def scan_receipt(file_path):
    """Extract receipt information using OCR."""

    text = extract_text(file_path)

    date_pattern = r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"
    date_match = re.search(date_pattern, text)

    receipt_date = date_match.group(0) if date_match else None

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    merchant = lines[0] if lines else None

    total = extract_amount(
        text,
        [
            "grand total",
            "total amount",
            "net amount",
            "total"
        ]
    )

    # Fallback for receipts where the total is not labelled clearly
    if total is None:
        amounts = re.findall(
            r"(?<!\d)(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}",
            text
        )

        if amounts:
            total = float(amounts[-1].replace(",", ""))

    tax = extract_amount(
        text,
        ["GST", "CGST", "SGST", "IGST", "tax"]
    )

    return {
        "merchant": merchant,
        "date": receipt_date,
        "total_amount": total,
        "tax_amount": tax,
        "raw_text": text,
        "status": "Scanned" if text.strip() else "No text detected"
    }


if __name__ == "__main__":
    print("ExpenseIQ Receipt Scanner is ready!")
