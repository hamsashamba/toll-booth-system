# toll/video_processing.py
import os
import re
import cv2
import easyocr
import numpy as np
from ultralytics import YOLO
import logging
from db.models import db, Vehicle, TollTransaction
from toll.infrastructure.camera_source import CameraSource
from toll.services.email_service import (send_toll_deduction_email,send_stolen_vehicle_alert)
# ------------------------------
# Config / Model
# ------------------------------
MODEL_PATH = "models/best.pt"      # put your best.pt in Project/models/best.pt
model = YOLO(MODEL_PATH).to('cuda')
logging.getLogger("ultralytics").setLevel(logging.ERROR)

# EasyOCR reader
reader = easyocr.Reader(["en"], gpu=True)

UPLOAD_FOLDER = "uploads"
PROCESSED_FOLDER = "processed"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)
def log(msg):
    print(f"[ANPR] {msg}", flush=True)

# ------------------------------
# DB Helpers
# ------------------------------
def log_transaction(plate_number, amount, status):
    tx = TollTransaction(vehicle_number=plate_number, amount=amount, status=status)
    db.session.add(tx)
    db.session.commit()

def get_toll_fee(vehicle_type):
    fees = {
        "Car": 50.0,
        "Truck": 120.0,
        "Bike": 20.0,
        "Bus": 80.0
    }
    return fees.get(vehicle_type, 50.0)

def handle_plate_detection(plate_number):
    """
    Check vehicle, mark stolen/deduct/insufficient and log TollTransaction.
    Returns a short status string for overlay/logging.
    """
    try:
        plate_number = plate_number.upper()
        vehicle = Vehicle.query.filter_by(vehicle_number=plate_number).first()

        if not vehicle:
            log("Result: Unregistered vehicle (no transaction logged)")
            return "Unregistered"


        if vehicle.is_stolen:
            log("Result: STOLEN vehicle detected 🚨")
            log_transaction(plate_number, 0.0, "stolen")
            # TODO: trigger email/SMS alert
            send_stolen_vehicle_alert(vehicle)
            return "STOLEN - ALERTED"

        toll_fee = get_toll_fee(vehicle.vehicle_type)
        log(f"Vehicle type={vehicle.vehicle_type}, fee={toll_fee}, balance={vehicle.toll_card_balance}")
        if (vehicle.toll_card_balance or 0.0) >= toll_fee:
            vehicle.toll_card_balance -= toll_fee
            log(f"Result: Toll deducted ₹{toll_fee}")
            log_transaction(plate_number, toll_fee, "deducted")
            db.session.commit()
            send_toll_deduction_email(vehicle,toll_fee)
            return f"Deducted ₹{toll_fee}"
        else:
            log("Result: Insufficient balance")
            log_transaction(plate_number, 0.0, "insufficient")
            return "Insufficient"
    except Exception as e:
        db.session.rollback()
        log(f"ERROR in handle_plate_detection: {e}")
        return "ERROR"

# ------------------------------
# OCR / Preprocess / Validation
# ------------------------------
def preprocess_crop_for_ocr(crop):
    """Resize + denoise + CLAHE to help OCR."""
    if crop is None or crop.size == 0:
        return None
    try:
        crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    except Exception:
        # fallback: use original if resize fails
        pass
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    blur = cv2.bilateralFilter(gray, 11, 17, 17)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(blur)
    return enhanced

def is_valid_plate(text: str) -> bool:
    """
    Validate OCR text for likely number-plate formats.
    - Try a common Indian plate regex first (e.g. KA01AB1234)
    - Fallback to generic alnum length check (6..13)
    """
    if not text:
        return False
    t = re.sub(r'[^A-Z0-9]', '', text.upper())

    # Indian-style: 2 letters + 1-2 digits + 1-2 letters + 4 digits  (approx)
    indian_pattern = r'^[A-Z]{2}[0-9]{1,2}[A-Z]{1,2}[0-9]{3,4}$'
    if re.match(indian_pattern, t):
        return True

    # Generic fallback (alnum string length between 6 and 13)
    if re.fullmatch(r'[A-Z0-9]{6,13}', t):
        return True

    return False

# ------------------------------
# Detection + OCR on a frame (stateful via detected_plates set)
# ------------------------------
def extract_plate_text_and_annotate(frame, detected_plates: set):
    """
    Run YOLO on a single frame, OCR detected crops with EasyOCR,
    update detected_plates set and run handle_plate_detection once per new plate.
    Returns annotated frame (cv2 image).
    """
    if frame is None:
        return frame

    # run model - ultralytics returns iterable of results
    results = model(frame)

    for res in results:
        # each res has .boxes
        for box in res.boxes:
            try:
                conf = float(box.conf) if hasattr(box, "conf") else 0.0
            except Exception:
                conf = 0.0
            if conf < 0.60:
                continue

            # xyxy may be a tensor; convert to ints
            xy = box.xyxy[0]
            x1, y1, x2, y2 = map(int, xy)

            # validate coords
            h, w = frame.shape[:2]
            x1 = max(0, min(w - 1, x1))
            x2 = max(0, min(w - 1, x2))
            y1 = max(0, min(h - 1, y1))
            y2 = max(0, min(h - 1, y2))
            if x2 <= x1 or y2 <= y1:
                continue

            crop = frame[y1:y2, x1:x2]
            processed = preprocess_crop_for_ocr(crop)
            if processed is None:
                continue

            # EasyOCR returns list of (bbox, text, confidence)
            try:
                ocr_results = reader.readtext(processed)
            except Exception:
                ocr_results = []

            best_text = None
            best_conf = 0.0
            for det in ocr_results:
                text = (det[1] or "").strip()
                conf_ocr = float(det[2] or 0.0)
                cleaned = re.sub(r'[^A-Z0-9]', '', text.upper())

                log(f"OCR raw='{text}' cleaned='{cleaned}' conf={conf_ocr:.2f}")

                if conf_ocr > best_conf and cleaned:
                    best_conf = conf_ocr
                    best_text = cleaned

            if best_text and best_conf >= 0.6 and is_valid_plate(best_text):
                log(f"Plate detected: {best_text} (confidence={best_conf:.2f})")
                # de-dup checks
                if best_text not in detected_plates:
                    log(f"New plate → processing toll logic: {best_text}")
                    detected_plates.add(best_text)
                    status = handle_plate_detection(best_text)
                else:
                    log(f"Duplicate plate ignored: {best_text}")
                    status = "Seen"

                # draw rectangle and labels
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, best_text, (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.putText(frame, status, (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

    return frame

# ------------------------------
# Webcam streaming generator
# ------------------------------


# ------------------------------
# Uploaded video processing
# ------------------------------
def process_uploaded_video(filepath):
    cap = cv2.VideoCapture(filepath)
    detected_plates = set()
    basename = os.path.basename(filepath)
    outpath = os.path.join(PROCESSED_FOLDER, f"processed_{basename}")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    out = cv2.VideoWriter(outpath, fourcc, fps, (width, height))

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break
        annotated = extract_plate_text_and_annotate(frame, detected_plates)
        out.write(annotated)

    cap.release()
    out.release()
    return outpath

# ------------------------------
# Single-image processing
# ------------------------------
def process_uploaded_image(image_path):
    frame = cv2.imread(image_path)
    if frame is None:
        return None

    # single-image: no need for long-lived set, just find first valid plate
    results = model(frame)
    for res in results:
        for box in res.boxes:
            try:
                conf = float(box.conf) if hasattr(box, "conf") else 0.0
            except Exception:
                conf = 0.0
            if conf < 0.60:
                continue
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            h, w = frame.shape[:2]
            x1 = max(0, min(w - 1, x1))
            x2 = max(0, min(w - 1, x2))
            y1 = max(0, min(h - 1, y1))
            y2 = max(0, min(h - 1, y2))
            if x2 <= x1 or y2 <= y1:
                continue
            crop = frame[y1:y2, x1:x2]
            processed = preprocess_crop_for_ocr(crop)
            if processed is None:
                continue
            try:
                ocr_results = reader.readtext(processed)
            except Exception:
                ocr_results = []
            best_text = None
            best_conf = 0.0
            for det in ocr_results:
                text = (det[1] or "").strip()
                conf_ocr = float(det[2] or 0.0)
                cleaned = re.sub(r'[^A-Z0-9]', '', text.upper())
                if conf_ocr > best_conf and cleaned:
                    best_conf = conf_ocr
                    best_text = cleaned
            if best_text and best_conf >= 0.6 and is_valid_plate(best_text):
                return best_text
    return None
