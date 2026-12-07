# Cookie-cam

A small local-network web-cam and motion-detected photo gallery for Raspberry Pi OS Trixie.

![Screenshots.](cookiecam.png)

## Features
- Picamera2 live stream and saved photos at 1280x720 using MJPEG.
- Configurable continuous or manual focus, including lens-position control.
- Centred digital zoom from 0% to 50%, applied consistently to the live feed, saved photos and motion analysis.
- Motion detection from a 320x180 analysis stream.
- Motion-triggered JPEG captures.
- Web gallery, manual snapshot and configurable sensitivity.
- Automatic deletion of photos older than the configured retention period (14 days by default).
- systemd startup service.

## Requirements
Raspberry Pi 3B+ or later, Raspberry Pi OS Trixie, CSI camera module 3.

## Install OS packages
```bash
sudo apt update
sudo apt full-upgrade -y
sudo apt install -y python3-picamera2 python3-flask python3-opencv python3-numpy python3-venv
```
Do not install Picamera2 using pip; use the Raspberry Pi OS package so it matches libcamera.

## Check the camera
```bash
rpicam-hello --list-cameras
rpicam-still -o ~/test.jpg
```
For a Camera Module 3, the sensor is commonly shown as `imx708` but may differ between production batches.

## Install the application
Extract the archive, open a terminal in the `cookie-cam` directory, then run:
```bash
chmod +x install.sh
./install.sh
```
The installer creates a restricted system account, installs the files under `/opt/cookie-cam`, and enables the service.

## Open the website
Find the Pi's address:
```bash
hostname -I
```
From another device on the same home network, open:
```text
http://PI-IP-ADDRESS:5000
```
For example, if the Pi address is `192.168.1.42`, use `http://192.168.1.42:5000`.

## Useful service commands
```bash
sudo systemctl status cookie-cam
sudo journalctl -u cookie-cam -f
sudo systemctl restart cookie-cam
sudo systemctl stop cookie-cam
```

## Configuration
Use the web page to set camera rotation, autofocus/manual lens position, digital zoom (0–50%), motion sensitivity (1–100), and photo retention (1–365 days). Settings are stored in `/opt/cookie-cam/settings.json`. The camera captures at 1920×1080, then crops/resizes to 1280×720. The motion-analysis image receives the same crop and rotation as the visible feed.

Sensitivity 1 is least sensitive; 100 is most sensitive. Start around 60 and adjust after observing the enclosure for a while. Note that autofocus can trigger motion detection at high levels, so you may need to set focus manually if high sensitivity is required.

## Important notes
- This is no login. Anyone who can reach the Pi on your home LAN can view the feed and photos. Keep it on a trusted network; do not port-forward port 5000 to the internet.
- MJPEG uses more network bandwidth than modern compressed streaming. 1280x720 is the requested size; if the Pi struggles with multiple viewers, lower the resolution or frame rate.
- Motion detection is based on frame differences. Changes in room lighting, shadows, or bedding can cause false captures. Tune sensitivity and camera placement.
