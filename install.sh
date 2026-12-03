#!/usr/bin/env bash
set -euo pipefail
APP_DIR="/opt/cookie-cam"
if ! id cookiecam >/dev/null 2>&1; then
  sudo useradd --system --home-dir "$APP_DIR" --shell /usr/sbin/nologin cookiecam
fi
sudo mkdir -p "$APP_DIR"
sudo cp -a . "$APP_DIR/"
sudo mkdir -p "$APP_DIR/photos"
sudo chown -R cookiecam:cookiecam "$APP_DIR"
sudo install -m 644 "$APP_DIR/cookie-cam.service" /etc/systemd/system/cookie-cam.service
sudo systemctl daemon-reload
sudo systemctl enable --now cookie-cam
echo
echo "Hamster Cam installed."
echo "Open http://$(hostname -I | awk '{print $1}'):5000"
echo "Logs: sudo journalctl -u cookie-cam -f"
