import cv2
from toll.infrastructure.camera_source import CameraSource
from toll.video_processing import extract_plate_text_and_annotate


def stream_frames(app, source):
    camera = CameraSource(source)
    detected_plates = set()

    # ✅ app context is pushed ONCE here
    with app.app_context():
        try:
            while True:
                success, frame = camera.read()
                if not success:
                    print("[STREAM] Frame NOT received")
                    break

                annotated = extract_plate_text_and_annotate(frame, detected_plates)

                _, buffer = cv2.imencode(".jpg", annotated)
                frame_bytes = buffer.tobytes()

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + frame_bytes +
                    b"\r\n"
                )
        finally:
            camera.release()
