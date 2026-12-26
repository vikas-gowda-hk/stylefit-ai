"""Pre-flight checks on a person photo, so obviously unusable photos never reach a paid GPU.

OpenCV measures exposure and sharpness. When MediaPipe and a pose model are installed
(`requirements-pose.txt` and POSE_MODEL_PATH), body landmarks are checked as well.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np

from app.core.config import get_settings
from app.models.catalogue import GarmentArea

logger = logging.getLogger("stylefit.photo_checks")

MIN_BRIGHTNESS, MAX_BRIGHTNESS, MIN_SHARPNESS = 45.0, 225.0, 25.0
# MediaPipe pose landmark indices
SHOULDERS, HIPS, KNEES, ANKLES = (11, 12), (23, 24), (25, 26), (27, 28)
REQUIRED = {
    GarmentArea.UPPER_BODY: (("shoulders", SHOULDERS), ("hips", HIPS)),
    GarmentArea.LOWER_BODY: (("hips", HIPS), ("knees", KNEES), ("ankles", ANKLES)),
    GarmentArea.FULL_BODY: (("shoulders", SHOULDERS), ("hips", HIPS), ("knees", KNEES)),
}


@dataclass(frozen=True, slots=True)
class PhotoCheck:
    code: str
    message: str
    blocking: bool


def measure(image: bytes) -> tuple[float, float, tuple[int, int]]:
    """Return (mean brightness, Laplacian sharpness, (width, height))."""
    grey = cv2.imdecode(np.frombuffer(image, np.uint8), cv2.IMREAD_GRAYSCALE)
    height, width = grey.shape
    # Sharpness depends on resolution, so compare every photo at the same width.
    scaled = cv2.resize(grey, (512, max(1, round(height * 512 / width))), interpolation=cv2.INTER_AREA)
    return float(scaled.mean()), float(cv2.Laplacian(scaled, cv2.CV_64F).var()), (width, height)


def check_quality(image: bytes) -> list[PhotoCheck]:
    brightness, sharpness, (width, height) = measure(image)
    checks = []
    if brightness < MIN_BRIGHTNESS:
        checks.append(PhotoCheck("too_dark", "This photo is very dark. Take it facing a window or a lamp.", True))
    elif brightness > MAX_BRIGHTNESS:
        checks.append(PhotoCheck("too_bright", "This photo is overexposed. Move away from direct light.", True))
    if sharpness < MIN_SHARPNESS:
        checks.append(PhotoCheck("blurry", "This photo looks blurry. A sharper one gives a better result.", False))
    if width > height:
        checks.append(PhotoCheck("landscape", "Portrait photos work best, with your body filling the frame.", False))
    return checks


def missing_parts(visibility: list[float], area: GarmentArea, threshold: float = 0.5) -> list[str]:
    """Name the body parts this garment needs that are not visible in the photo."""
    return [part for part, points in REQUIRED[area] if min(visibility[i] for i in points) < threshold]


@lru_cache
def _pose_landmarker():
    path = get_settings().pose_model_path
    if not path:
        return None
    try:
        from mediapipe.tasks import python as tasks
        from mediapipe.tasks.python import vision
    except ImportError:
        logger.warning("POSE_MODEL_PATH is set but mediapipe is not installed; pose checks are off")
        return None
    options = vision.PoseLandmarkerOptions(base_options=tasks.BaseOptions(model_asset_path=path), num_poses=2)
    return vision.PoseLandmarker.create_from_options(options)


def check_pose(image: bytes, area: GarmentArea) -> list[PhotoCheck]:
    landmarker = _pose_landmarker()
    if landmarker is None:
        return []
    import mediapipe as mp

    rgb = cv2.cvtColor(cv2.imdecode(np.frombuffer(image, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    poses = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).pose_landmarks
    if not poses:
        return [
            PhotoCheck("no_person", "We could not find a person in this photo. Use a clear, front-facing photo.", True)
        ]
    checks = []
    if len(poses) > 1:
        checks.append(PhotoCheck("several_people", "More than one person is visible. Use a photo of just you.", True))
    missing = missing_parts([point.visibility for point in poses[0]], area)
    if missing:
        checks.append(
            PhotoCheck("body_cropped", f"Your {' and '.join(missing)} should be visible for this garment.", False)
        )
    return checks


def check_photo(image: bytes, area: GarmentArea) -> list[PhotoCheck]:
    return check_quality(image) + check_pose(image, area)
