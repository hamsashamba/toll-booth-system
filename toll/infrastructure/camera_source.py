import cv2


class CameraSource:
    def __init__(self, source):
        # If webcam index is passed as string, convert to int
        if isinstance(source, str) and source.isdigit():
            source = int(source)

        self.cap = cv2.VideoCapture(source)

        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open camera source: {source}")

    def read(self):
        return self.cap.read()

    def release(self):
        self.cap.release()
