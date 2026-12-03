from datetime import datetime
from pathlib import Path
from flask import Flask, Response, jsonify, render_template, request, send_from_directory, abort
from camera import CameraService
from config import load_settings, save_settings, PHOTO_DIR, HOST, PORT

app = Flask(__name__)
camera = CameraService()
camera.start()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/gallery")
def gallery():
    return render_template("gallery.html")

@app.route("/video_feed")
def video_feed():
    return Response(camera.mjpeg_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame",
                    headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                             "Pragma": "no-cache"})

@app.route("/api/status")
def status():
    return jsonify(camera.status())

@app.route("/api/settings", methods=["GET", "POST"])
def settings():
    if request.method == "GET":
        return jsonify(load_settings())
    data = request.get_json(silent=True) or {}
    current = load_settings()
    if "sensitivity" in data:
        current["sensitivity"] = max(1, min(100, int(data["sensitivity"])))
    if "rotation" in data:
        rotation = int(data["rotation"])
        if rotation in (0, 90, 180, 270):
            current["rotation"] = rotation
    if "retention_days" in data:
        current["retention_days"] = max(1, min(365, int(data["retention_days"])))
    if "motion_enabled" in data:
        current["motion_enabled"] = bool(data["motion_enabled"])
    if "autofocus" in data:
        current["autofocus"] = bool(data["autofocus"])
    if "lens_position" in data:
        current["lens_position"] = max(0.0, min(10.0, float(data["lens_position"])))
    if "zoom" in data:
        current["zoom"] = max(0, min(50, int(data["zoom"])))
    save_settings(current)
    return jsonify(current)

@app.route("/api/photos")
def photos():
    result = []
    for path in sorted(PHOTO_DIR.glob("*.jpg"), key=lambda p: p.stat().st_mtime, reverse=True):
        stat = path.stat()
        result.append({
            "name": path.name,
            "url": f"/photos/{path.name}",
            "timestamp": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec="seconds"),
            "bytes": stat.st_size
        })
    return jsonify(result)

@app.route("/photos/<path:filename>")
def photo_file(filename):
    # Only serve simple JPEG filenames from the dedicated photo directory.
    if not filename.lower().endswith(".jpg") or Path(filename).name != filename:
        abort(404)
    return send_from_directory(PHOTO_DIR, filename)

@app.route("/api/snapshot", methods=["POST"])
def snapshot():
    filename = camera.take_snapshot()
    if not filename:
        return jsonify({"ok": False, "error": "Camera is not ready"}), 503
    return jsonify({"ok": True, "filename": filename})

if __name__ == "__main__":
    app.run(host=HOST, port=PORT, threaded=True, use_reloader=False)
