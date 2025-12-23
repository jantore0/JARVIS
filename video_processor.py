"""video_processor.py

Simple OpenCV-based face detection utilities.

Provides:
- `detect_faces_in_image(image_path, output_path=None)`
- `run_webcam()` for real-time detection using the default webcam

Usage (from command line):
python video_processor.py --mode webcam
python video_processor.py --mode image --image path/to/photo.jpg

Requires: opencv-python
"""
from __future__ import annotations

import argparse
import os
import time
import subprocess
import platform
from typing import List, Tuple, Union

import cv2


def _get_default_cascade_path() -> str:
	return os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")


def detect_faces_frame(frame, scaleFactor: float = 1.1, minNeighbors: int = 5) -> Tuple[List[Tuple[int, int, int, int]], any]:
	"""Detect faces in a BGR OpenCV frame.

	Returns a tuple (faces, annotated_frame) where `faces` is a list of (x, y, w, h).
	"""
	gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
	cascade_path = _get_default_cascade_path()
	face_cascade = cv2.CascadeClassifier(cascade_path)
	faces = face_cascade.detectMultiScale(gray, scaleFactor=scaleFactor, minNeighbors=minNeighbors)

	annotated = frame.copy()
	for (x, y, w, h) in faces:
		cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 0), 2)
	return list(faces), annotated


def detect_faces_in_image(image_path: str, output_path: str | None = None, show: bool = False) -> List[Tuple[int, int, int, int]]:
	"""Detect faces in an image file and optionally save or show the annotated result.

	Returns list of (x, y, w, h).
	"""
	if not os.path.exists(image_path):
		raise FileNotFoundError(f"Image not found: {image_path}")
	img = cv2.imread(image_path)
	if img is None:
		raise ValueError(f"Failed to read image: {image_path}")
	faces, annotated = detect_faces_frame(img)
	if output_path:
		cv2.imwrite(output_path, annotated)
	if show:
		cv2.imshow("Face Detection", annotated)
		cv2.waitKey(0)
		cv2.destroyAllWindows()
	return faces


def run_webcam(source: Union[int, str] = 0, window_name: str = "Face Detection") -> None:
	"""Open the webcam and run face detection. Controls:
	- Press 'q' to quit
	- Press 's' to save a snapshot to the current directory
	"""
	# Accept either a numeric index or a DirectShow device string like "video=FriendlyName".
	cap = None
	try:
		if isinstance(source, str):
			# If running on Windows, prefer DirectShow backend for named devices
			if platform.system() == "Windows" and hasattr(cv2, "CAP_DSHOW"):
				cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
			else:
				cap = cv2.VideoCapture(source)
		else:
			cap = cv2.VideoCapture(int(source))

		if not cap or not cap.isOpened():
			raise RuntimeError(f"Unable to open video source: {source}")
	except Exception:
		if cap:
			try:
				cap.release()
			except Exception:
				pass
		raise

	snapshot_dir = os.path.abspath("snapshots")
	os.makedirs(snapshot_dir, exist_ok=True)

	try:
		while True:
			ret, frame = cap.read()
			if not ret:
				break
			faces, annotated = detect_faces_frame(frame)
			cv2.imshow(window_name, annotated)

			key = cv2.waitKey(1) & 0xFF
			if key == ord("q"):
				break
			if key == ord("s"):
				ts = int(time.time())
				filename = os.path.join(snapshot_dir, f"snapshot_{ts}.jpg")
				cv2.imwrite(filename, annotated)
				print(f"Saved snapshot: {filename}")
	finally:
		cap.release()
		cv2.destroyAllWindows()


def list_available_cameras(max_index: int = 8, use_dshow: bool = True) -> List[int]:
	"""Return a list of available camera indices by attempting to open them.

	On Windows, using `cv2.CAP_DSHOW` can make camera selection more reliable.
	"""
	available = []
	for i in range(max_index + 1):
		try:
			if use_dshow and hasattr(cv2, "CAP_DSHOW"):
				cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
			else:
				cap = cv2.VideoCapture(i)
			opened = cap.isOpened()
			if opened:
				# try to grab a frame to confirm
				ret, _ = cap.read()
				if ret:
					available.append(i)
			cap.release()
		except Exception:
			# ignore and continue
			try:
				cap.release()
			except Exception:
				pass
	return available


def _get_windows_camera_names_powershell() -> List[str]:
	"""Try to enumerate camera friendly names on Windows using PowerShell.

	Returns a list of friendly names (may be empty). This uses `Get-PnpDevice -Class Camera` and
	extracts the `FriendlyName` property. If PowerShell or the command is unavailable, returns [].
	"""
	if platform.system() != "Windows":
		return []

	try:
		cmd = [
			"powershell",
			"-NoProfile",
			"-Command",
			"Get-PnpDevice -Class Camera | Select-Object -Property FriendlyName | ConvertTo-Json"
		]
		proc = subprocess.run(cmd, capture_output=True, text=True, timeout=4)
		out = proc.stdout.strip()
		if not out:
			return []

		import json as _json

		# PowerShell ConvertTo-Json returns either an array or a single object
		try:
			parsed = _json.loads(out)
		except Exception:
			return []

		names: List[str] = []
		if isinstance(parsed, list):
			for item in parsed:
				fn = item.get('FriendlyName') if isinstance(item, dict) else None
				if fn:
					names.append(fn)
		elif isinstance(parsed, dict):
			fn = parsed.get('FriendlyName')
			if fn:
				names.append(fn)

		# Deduplicate while preserving order
		seen = set()
		ordered = []
		for n in names:
			if n not in seen:
				ordered.append(n)
				seen.add(n)
		return ordered
	except Exception:
		return []


def choose_camera(prefer_usb: bool = True, max_index: int = 8) -> Union[int, str]:
	"""Choose a preferred camera source.

	On Windows this attempts to enumerate camera friendly names via PowerShell and prefers
	devices whose friendly name contains 'usb' (case-insensitive). It will try to open
	those devices using DirectShow device string `"video=<FriendlyName>"`.

	If that fails, falls back to numeric indices (preferring non-zero indices assuming
	those are external webcams).

	Returns either an int index or a string suitable to pass to `cv2.VideoCapture` with
	the DirectShow backend (e.g. `"video=Logitech HD Webcam"`).
	"""
	# Windows-specific path: try to enumerate friendly names
	if platform.system() == "Windows":
		names = _get_windows_camera_names_powershell()
		if names:
			# Candidate ordering: USB-like names first (contain 'usb' or 'uac' or 'logitech')
			usb_keywords = ("usb", "uac", "logitech", "hd webcam", "webcam", "camera")
			usb_candidates = [n for n in names if any(k in n.lower() for k in usb_keywords)]
			other_candidates = [n for n in names if n not in usb_candidates]

			# Try usb candidates first, then others
			for candidate in usb_candidates + other_candidates:
				device_string = f"video={candidate}"
				try:
					cap = cv2.VideoCapture(device_string, cv2.CAP_DSHOW)
					opened = cap.isOpened()
					if opened:
						# try to grab a frame
						ret, _ = cap.read()
						cap.release()
						if ret:
							return device_string
					else:
						cap.release()
				except Exception:
					try:
						cap.release()
					except Exception:
						pass

	# Fallback: numeric indices (prefer non-zero)
	cams = list_available_cameras(max_index=max_index, use_dshow=(platform.system() == "Windows"))
	if not cams:
		return 0
	# prefer non-zero (external) cameras
	for c in cams:
		if c != 0:
			return c
	return cams[0]


def _parse_args() -> argparse.Namespace:
	p = argparse.ArgumentParser(description="Simple face detection utility using OpenCV")
	p.add_argument("--mode", choices=("webcam", "image"), default="webcam", help="Run mode")
	p.add_argument("--image", help="Path to an image file for --mode image")
	p.add_argument("--out", help="Optional output path for annotated image (image mode)")
	p.add_argument("--source", type=int, default=0, help="Video source index (camera). Use --list-cameras to enumerate available indices.")
	p.add_argument("--list-cameras", action="store_true", help="List available camera indices and exit")
	return p.parse_args()


def _main() -> None:
	args = _parse_args()
	if getattr(args, "list_cameras", False):
		cams = list_available_cameras()
		if cams:
			print("Available camera indices:", ", ".join(map(str, cams)))
		else:
			print("No cameras detected (tried indices 0..8).")
		return
	if args.mode == "webcam":
		print(f"Starting webcam face detection on source={args.source}. Press 'q' to quit, 's' to save snapshot.")
		run_webcam(source=args.source)
	else:
		if not args.image:
			raise SystemExit("--image is required for image mode")
		out = args.out or (os.path.splitext(args.image)[0] + "_annotated.jpg")
		faces = detect_faces_in_image(args.image, output_path=out, show=False)
		print(f"Detected {len(faces)} faces. Annotated image saved to: {out}")


if __name__ == "__main__":
	_main()

