import threading
import time
from datetime import datetime
import cv2
import numpy as np
from picamera2 import Picamera2
from libcamera import controls

from config import PHOTO_DIR, load_settings


class CameraService:
    OUTPUT_SIZE = (1280, 720)
    ANALYSIS_SIZE = (320, 180)
    CAPTURE_SIZE = (1920, 1080)

    def __init__(self):
        self.camera = None
        self.lock = threading.RLock()
        self.frame_condition = threading.Condition()
        self.latest_jpeg = None
        self.frame_id = 0
        self.running = False
        self.ready = False
        self.error = None
        self.last_motion = None
        self.last_snapshot = None
        self.motion_score = 0.0
        self._thread = None
        self._cleanup_last = 0
        self._focus_signature = None
        self._focus_settle_until = 0.0

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self.running = True
        self._thread = threading.Thread(target=self._camera_loop, daemon=True)
        self._thread.start()

    @staticmethod
    def _crop_and_resize(frame, zoom_percent, output_size):
        """Apply a centred 0-50% digital zoom, then produce the requested size."""
        height, width = frame.shape[:2]
        zoom = max(0.0, min(50.0, float(zoom_percent)))
        factor = 1.0 + zoom / 100.0
        crop_width = max(1, int(round(width / factor)))
        crop_height = max(1, int(round(height / factor)))
        left = (width - crop_width) // 2
        top = (height - crop_height) // 2
        cropped = frame[top:top + crop_height, left:left + crop_width]
        interpolation = cv2.INTER_AREA if (
            crop_width > output_size[0] or crop_height > output_size[1]
        ) else cv2.INTER_LINEAR
        return cv2.resize(cropped, output_size, interpolation=interpolation)

    @staticmethod
    def _rotate(frame, rotation):
        if rotation == 90:
            return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        if rotation == 180:
            return cv2.rotate(frame, cv2.ROTATE_180)
        if rotation == 270:
            return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        return frame

    def _apply_focus_settings(self, settings):
        autofocus = bool(settings.get("autofocus", True))
        lens_position = max(0.0, min(10.0, float(settings.get("lens_position", 2.0))))
        signature = (autofocus, round(lens_position, 1))
        if signature == self._focus_signature:
            return

        with self.lock:
            if autofocus:
                self.camera.set_controls({
                    "AfMode": controls.AfModeEnum.Continuous
                })
            else:
                self.camera.set_controls({
                    "AfMode": controls.AfModeEnum.Manual,
                    "LensPosition": lens_position
                })
        self._focus_signature = signature
        # Ignore the short image change caused by switching focus modes/position.
        self._focus_settle_until = time.monotonic() + 1.5

    def _camera_loop(self):
        try:
            self.camera = Picamera2()
            config = self.camera.create_video_configuration(
                main={"size": self.CAPTURE_SIZE, "format": "BGR888"},
                lores={"size": (640, 360), "format": "YUV420"},
                buffer_count=4
            )
            self.camera.configure(config)
            self.camera.start()
            self._apply_focus_settings(load_settings())
            time.sleep(2)
            self.ready = True
            previous = None
            consecutive = 0
            last_capture = 0.0

            while self.running:
                started = time.monotonic()
                settings = load_settings()
                self._apply_focus_settings(settings)
                zoom = float(settings.get("zoom", 0))
                rotation = int(settings.get("rotation", 0))

                with self.lock:
                    request = self.camera.capture_request()
                    try:
                        main = request.make_array("main")
                        low = request.make_array("lores")
                        metadata = request.get_metadata()
                    finally:
                        request.release()

                # Preserve the project's established channel conversion.
                frame = cv2.cvtColor(main, cv2.COLOR_RGB2BGR)
                frame = self._crop_and_resize(frame, zoom, self.OUTPUT_SIZE)
                frame = self._rotate(frame, rotation)

                # All browser clients share this single encoded 1280x720 frame.
                ok, encoded = cv2.imencode(
                    ".jpg",
                    frame,
                    [cv2.IMWRITE_JPEG_QUALITY, 80]
                )
                if ok:
                    with self.frame_condition:
                        self.latest_jpeg = encoded.tobytes()
                        self.frame_id += 1
                        self.frame_condition.notify_all()

                # Use only the Y (luma) plane, then apply the identical crop,
                # scale and rotation as the visible feed before comparing frames.
                low_y = low[:360, :640]
                gray = self._crop_and_resize(
                    low_y, zoom, self.ANALYSIS_SIZE
                )
                gray = self._rotate(gray, rotation)

                autofocus = bool(settings.get("autofocus", True))
                focus_scanning = False
                if autofocus:
                    try:
                        focus_scanning = (
                            int(metadata.get("AfState", -1))
                            == int(controls.AfStateEnum.Scanning)
                        )
                    except (TypeError, ValueError, AttributeError):
                        focus_scanning = False
                if focus_scanning:
                    # Keep extending the settling window while the lens hunts.
                    self._focus_settle_until = time.monotonic() + 0.8
                focus_settling = time.monotonic() < self._focus_settle_until

                if previous is not None and settings.get("motion_enabled", True):
                    if focus_scanning or focus_settling:
                        self.motion_score = 0.0
                        consecutive = 0
                    else:
                        diff = cv2.absdiff(gray, previous)
                        # Ignore tiny sensor noise, but make small real movements
                        # detectable at the high end of the sensitivity scale.
                        _, mask = cv2.threshold(diff, 18, 255, cv2.THRESH_BINARY)
                        ratio = float(np.count_nonzero(mask)) / mask.size
                        self.motion_score = ratio * 100.0
                        sensitivity = max(
                            1, min(100, int(settings.get("sensitivity", 75)))
                        )
                        trigger_ratio = 0.1 * ((100 - sensitivity) / 99) ** 2 + 0.001
                        if ratio >= trigger_ratio:
                            consecutive += 1
                        else:
                            consecutive = 0

                        now = time.monotonic()
                        required = int(settings.get("min_motion_frames", 2))
                        cooldown = int(settings.get("cooldown_seconds", 10))
                        if consecutive >= required and now - last_capture >= cooldown:
                            self._save_photo()
                            self.last_motion = datetime.now().astimezone().isoformat(
                                timespec="seconds"
                            )
                            last_capture = now
                            consecutive = 0
                else:
                    self.motion_score = 0.0
                    consecutive = 0

                previous = gray
                self._cleanup_if_due()
                elapsed = time.monotonic() - started
                time.sleep(max(0.01, 0.10 - elapsed))
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.ready = False
        finally:
            self.ready = False
            if self.camera:
                try:
                    self.camera.stop()
                    self.camera.close()
                except Exception:
                    pass

    def _save_photo(self):
        filename = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3] + ".jpg"
        path = PHOTO_DIR / filename
        try:
            with self.lock:
                self.camera.capture_file(str(path), name="main")

            settings = load_settings()
            photo = cv2.imread(str(path))
            if photo is None:
                raise RuntimeError("Could not read captured image")
            photo = self._crop_and_resize(
                photo, settings.get("zoom", 0), self.OUTPUT_SIZE
            )
            photo = self._rotate(photo, int(settings.get("rotation", 0)))
            if not cv2.imwrite(str(path), photo, [cv2.IMWRITE_JPEG_QUALITY, 95]):
                raise RuntimeError("Could not write processed photo")
            self.last_snapshot = filename
        except Exception as exc:
            self.error = f"Photo capture failed: {exc}"

    def take_snapshot(self):
        if not self.ready:
            return None
        self._save_photo()
        return self.last_snapshot

    def _cleanup_if_due(self):
        now = time.time()
        if now - self._cleanup_last < 3600:
            return
        self._cleanup_last = now
        days = int(load_settings().get("retention_days", 30))
        cutoff = datetime.now().timestamp() - days * 86400
        for path in PHOTO_DIR.glob("*.jpg"):
            try:
                if path.stat().st_mtime < cutoff:
                    path.unlink()
            except OSError:
                pass

    def mjpeg_stream(self):
        last_seen = -1
        while self.running:
            with self.frame_condition:
                self.frame_condition.wait_for(
                    lambda: self.frame_id > last_seen or not self.running,
                    timeout=2
                )
                frame = self.latest_jpeg if self.frame_id > last_seen else None
                if frame is not None:
                    last_seen = self.frame_id
            if frame:
                yield (b"--frame\r\n"
                       b"Content-Type: image/jpeg\r\n"
                       b"Cache-Control: no-cache\r\n\r\n" + frame + b"\r\n")

    def status(self):
        return {
            "ready": self.ready,
            "error": self.error,
            "motion_enabled": load_settings().get("motion_enabled", True),
            "motion_score": round(self.motion_score, 3),
            "last_motion": self.last_motion,
            "last_snapshot": self.last_snapshot
        }
