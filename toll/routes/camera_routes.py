from flask import Blueprint, Response, request, current_app
from toll.video.stream_processor import stream_frames
import os,mimetypes
camera_bp = Blueprint("camera", __name__)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
@camera_bp.route("/camera/live")
def live_camera():
    source = request.args.get("source", "0")

    # 👇 PUSH APP CONTEXT HERE (CORRECT PLACE)
    app = current_app._get_current_object()

    return Response(
        stream_frames(app, source),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )
@camera_bp.route("/upload", methods=["POST"])
def upload_media():
    if "media" not in request.files:
        return "No file uploaded", 400

    file = request.files["media"]
    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    mime_type, _ = mimetypes.guess_type(filepath)

    # ---- VIDEO ----
    if mime_type and mime_type.startswith("video"):
        output_path = process_uploaded_video(filepath)
        return send_file(output_path, as_attachment=True)

    # ---- IMAGE ----
    elif mime_type and mime_type.startswith("image"):
        plate = process_uploaded_image(filepath)
        return f"Detected plate: {plate}" if plate else "No plate detected"

    return "Unsupported file type", 400