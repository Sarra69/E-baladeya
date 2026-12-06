import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path


SUPPORTED_SIDES = ("front", "back")
MIN_FIELD_CONFIDENCE = 0.60
MIN_CARD_AREA_RATIO = 0.20
CIN_TEMPLATE_DIRECTORY = Path(__file__).resolve().parent / "assets" / "cin_templates"
CIN_TEMPLATE_PATHS = {
    "front": CIN_TEMPLATE_DIRECTORY / "tunisian_cin_front_template.png",
    "back": CIN_TEMPLATE_DIRECTORY / "tunisian_cin_back_template.png",
}
CIN_TEMPLATE_MASK_PATHS = {
    "front": CIN_TEMPLATE_DIRECTORY / "tunisian_cin_front_template_mask.png",
    "back": CIN_TEMPLATE_DIRECTORY / "tunisian_cin_back_template_mask.png",
}
MIN_TEMPLATE_INLIERS = 8
MIN_TEMPLATE_INLIER_RATIO = 0.30
MIN_TEMPLATE_COVERAGE = 0.015
MIN_IMAGE_FEATURES = 20
MIN_IMAGE_SHARPNESS = 8.0
MIN_BACK_FINGERPRINT_EDGE_DENSITY = 0.12
MIN_BACK_BARCODE_EDGE_DENSITY = 0.10
MIN_BACK_BARCODE_VERTICAL_RATIO = 1.15
CIN_NUMBER_REGION = (0.32, 0.27, 0.70, 0.46)

FIELD_LABELS = {
    "front": {
        "family_name": ("اللقب",),
        "first_name": ("الاسم",),
        "date_of_birth": ("تاريخ الولادة", "تاريخ الولاده", "الولادة"),
        "place_of_birth": ("مكانها",),
    },
    "back": {
        "mother_name": ("اسم ولقب الأم", "اسم ولقب الام"),
        "profession": ("المهنة", "المهنه"),
        "address": ("العنوان",),
        "blood_group_abo": ("gs",),
        "blood_group_rh": ("rh",),
    },
}

UNCONFIRMED_FIELDS = {
    "front": ("father_lineage", "grandfather_lineage"),
    "back": (),
}

ARABIC_DIGITS = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
    "01234567890123456789",
)


class CINOCRDependencyError(RuntimeError):
    """Raised when an OCR or image-processing dependency is unavailable."""


class CINImageValidationError(ValueError):
    """Raised when a CIN image is not suitable for OCR."""

    def __init__(self, classification, message):
        super().__init__(message)
        self.classification = classification


@dataclass(frozen=True)
class OCRDetection:
    text: str
    confidence: float
    polygon: list


@dataclass(frozen=True)
class PreparedCINImage:
    image: object
    card_detected: bool
    classification: dict


def _normalize_label(text):
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(
        char for char in normalized
        if not unicodedata.combining(char) and char != "\u0640"
    ).casefold().strip()


def _load_cv2():
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise CINOCRDependencyError(
            "CIN OCR requires OpenCV and numpy."
        ) from exc
    return cv2, np


def _read_image(source):
    cv2, np = _load_cv2()
    if isinstance(source, (str, Path)):
        image_bytes = Path(source).read_bytes()
    elif isinstance(source, bytes):
        image_bytes = source
    elif hasattr(source, "read"):
        image_bytes = source.read()
        if hasattr(source, "seek"):
            source.seek(0)
    else:
        raise TypeError("Image source must be a path, bytes, or file object.")

    image = cv2.imdecode(
        np.frombuffer(image_bytes, dtype=np.uint8),
        cv2.IMREAD_COLOR,
    )
    if image is None:
        raise ValueError("The supplied file is not a readable image.")
    return image


def _order_corners(points, np):
    points = np.asarray(points, dtype="float32")
    ordered = np.zeros((4, 2), dtype="float32")
    sums = points.sum(axis=1)
    differences = np.diff(points, axis=1).reshape(-1)
    ordered[0] = points[sums.argmin()]
    ordered[2] = points[sums.argmax()]
    ordered[1] = points[differences.argmin()]
    ordered[3] = points[differences.argmax()]
    return ordered


def _detect_and_rectify(image):
    cv2, np = _load_cv2()
    height, width = image.shape[:2]
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(grayscale, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 130)
    edges = cv2.morphologyEx(
        edges,
        cv2.MORPH_CLOSE,
        np.ones((5, 5), dtype=np.uint8),
    )
    contours, _ = cv2.findContours(
        edges,
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_SIMPLE,
    )
    contours = sorted(
        contours,
        key=cv2.contourArea,
        reverse=True,
    )

    card_corners = None
    for contour in contours:
        if cv2.contourArea(contour) < height * width * MIN_CARD_AREA_RATIO:
            break
        perimeter = cv2.arcLength(contour, True)
        approximation = cv2.approxPolyDP(contour, perimeter * 0.02, True)
        if len(approximation) == 4 and cv2.isContourConvex(approximation):
            card_corners = _order_corners(
                approximation.reshape(4, 2),
                np,
            )
            break

    if card_corners is None:
        return image, False

    top_left, top_right, bottom_right, bottom_left = card_corners
    target_width = int(max(
        np.linalg.norm(bottom_right - bottom_left),
        np.linalg.norm(top_right - top_left),
    ))
    target_height = int(max(
        np.linalg.norm(top_right - bottom_right),
        np.linalg.norm(top_left - bottom_left),
    ))
    if target_width < 2 or target_height < 2:
        return image, False

    target = np.array([
        [0, 0],
        [target_width - 1, 0],
        [target_width - 1, target_height - 1],
        [0, target_height - 1],
    ], dtype="float32")
    transform = cv2.getPerspectiveTransform(card_corners, target)
    rectified = cv2.warpPerspective(
        image,
        transform,
        (target_width, target_height),
    )
    return rectified, True


@lru_cache(maxsize=2)
def _load_cin_template(side):
    cv2, _ = _load_cv2()
    if side not in CIN_TEMPLATE_PATHS:
        raise ValueError(f"side must be one of: {', '.join(SUPPORTED_SIDES)}")
    path = CIN_TEMPLATE_PATHS[side]
    template = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if template is None:
        raise CINOCRDependencyError(
            f"The required Tunisian CIN {side} reference image is missing "
            f"or unreadable: {path.name}"
        )
    return template


@lru_cache(maxsize=2)
def _load_cin_template_mask(side):
    cv2, _ = _load_cv2()
    if side not in CIN_TEMPLATE_MASK_PATHS:
        raise ValueError(f"side must be one of: {', '.join(SUPPORTED_SIDES)}")
    path = CIN_TEMPLATE_MASK_PATHS[side]
    mask = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        raise CINOCRDependencyError(
            f"The required Tunisian CIN {side} feature mask is missing "
            f"or unreadable: {path.name}"
        )
    template = _load_cin_template(side)
    if mask.shape != template.shape:
        raise CINOCRDependencyError(
            f"The Tunisian CIN {side} feature mask does not match its "
            "reference image dimensions."
        )
    return mask


@lru_cache(maxsize=2)
def _template_features(side):
    cv2, _ = _load_cv2()
    template = _load_cin_template(side)
    mask = _load_cin_template_mask(side)
    detector = cv2.ORB_create(nfeatures=2000, fastThreshold=8)
    keypoints, descriptors = detector.detectAndCompute(template, mask)
    return template.shape, keypoints, descriptors


def _template_match_score(side, image_keypoints, image_descriptors):
    cv2, np = _load_cv2()
    template_shape, template_keypoints, template_descriptors = (
        _template_features(side)
    )
    result = {
        "matches": 0,
        "inliers": 0,
        "inlier_ratio": 0.0,
        "coverage": 0.0,
    }
    if (
        image_descriptors is None
        or template_descriptors is None
        or len(image_keypoints) < 4
        or len(template_keypoints) < 4
    ):
        return result

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    pairs = matcher.knnMatch(
        template_descriptors,
        image_descriptors,
        k=2,
    )
    matches = [
        first
        for pair in pairs
        if len(pair) == 2
        for first, second in [pair]
        if first.distance < 0.75 * second.distance
    ]
    result["matches"] = len(matches)
    if len(matches) < 4:
        return result

    template_points = np.float32([
        template_keypoints[match.queryIdx].pt
        for match in matches
    ]).reshape(-1, 1, 2)
    image_points = np.float32([
        image_keypoints[match.trainIdx].pt
        for match in matches
    ]).reshape(-1, 1, 2)
    _, inlier_mask = cv2.findHomography(
        template_points,
        image_points,
        cv2.RANSAC,
        5.0,
    )
    if inlier_mask is None:
        return result

    inlier_indices = np.flatnonzero(inlier_mask.ravel())
    inlier_ratio = round(len(inlier_indices) / len(matches), 4)
    result.update({
        "inliers": len(inlier_indices),
        "inlier_ratio": inlier_ratio,
    })
    if len(inlier_indices) < 3:
        return result

    inlier_points = template_points[inlier_indices]
    hull = cv2.convexHull(
        inlier_points.astype(np.float32, copy=False)
    )
    if hull is None or len(hull) < 3:
        return result
    coverage = cv2.contourArea(hull) / (
        template_shape[0] * template_shape[1]
    )
    result["coverage"] = round(coverage, 4)
    return result


def _align_image_to_template(image, side):
    cv2, np = _load_cv2()
    template = _load_cin_template(side)
    template_shape, template_keypoints, template_descriptors = (
        _template_features(side)
    )
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    detector = cv2.ORB_create(nfeatures=2000, fastThreshold=8)
    image_keypoints, image_descriptors = detector.detectAndCompute(
        grayscale,
        None,
    )
    if image_descriptors is None or template_descriptors is None:
        return None

    pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(
        template_descriptors,
        image_descriptors,
        k=2,
    )
    matches = [
        first
        for pair in pairs
        if len(pair) == 2
        for first, second in [pair]
        if first.distance < 0.75 * second.distance
    ]
    if len(matches) < MIN_TEMPLATE_INLIERS:
        return None

    template_points = np.float32([
        template_keypoints[match.queryIdx].pt
        for match in matches
    ]).reshape(-1, 1, 2)
    image_points = np.float32([
        image_keypoints[match.trainIdx].pt
        for match in matches
    ]).reshape(-1, 1, 2)
    transform, inlier_mask = cv2.findHomography(
        image_points,
        template_points,
        cv2.RANSAC,
        5.0,
    )
    if transform is None or inlier_mask is None:
        return None

    inlier_indices = np.flatnonzero(inlier_mask.ravel())
    if len(inlier_indices) < MIN_TEMPLATE_INLIERS:
        return None
    if len(inlier_indices) / len(matches) < MIN_TEMPLATE_INLIER_RATIO:
        return None
    inlier_points = template_points[inlier_indices]
    hull = cv2.convexHull(inlier_points.astype(np.float32, copy=False))
    if hull is None or len(hull) < 3:
        return None
    coverage = cv2.contourArea(hull) / (
        template_shape[0] * template_shape[1]
    )
    if coverage < MIN_TEMPLATE_COVERAGE:
        return None

    return cv2.warpPerspective(
        image,
        transform,
        (template.shape[1], template.shape[0]),
    )


def _back_layout_score(image):
    cv2, np = _load_cv2()
    height, width = image.shape[:2]
    normalized = cv2.resize(
        image,
        (530, 330),
        interpolation=(
            cv2.INTER_AREA if width > 530 or height > 330 else cv2.INTER_CUBIC
        ),
    )
    grayscale = cv2.cvtColor(normalized, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(grayscale, 50, 150)
    fingerprint = grayscale[72:231, 365:519]
    fingerprint_edges = edges[72:231, 365:519]
    barcode = grayscale[264:327, 116:414]
    barcode_edges = edges[264:327, 116:414]
    horizontal_gradient = cv2.Sobel(
        barcode,
        cv2.CV_32F,
        1,
        0,
        ksize=3,
    )
    vertical_gradient = cv2.Sobel(
        barcode,
        cv2.CV_32F,
        0,
        1,
        ksize=3,
    )
    horizontal_energy = float(np.abs(horizontal_gradient).mean())
    vertical_energy = float(np.abs(vertical_gradient).mean())
    fingerprint_edge_density = float(np.mean(fingerprint_edges > 0))
    barcode_edge_density = float(np.mean(barcode_edges > 0))
    vertical_ratio = horizontal_energy / max(vertical_energy, 1.0)
    fingerprint_detected = (
        float(fingerprint.std()) >= 20.0
        and fingerprint_edge_density >= MIN_BACK_FINGERPRINT_EDGE_DENSITY
    )
    barcode_detected = (
        barcode_edge_density >= MIN_BACK_BARCODE_EDGE_DENSITY
        and vertical_ratio >= MIN_BACK_BARCODE_VERTICAL_RATIO
    )
    return {
        "detected": fingerprint_detected and barcode_detected,
        "fingerprint_edge_density": round(fingerprint_edge_density, 4),
        "barcode_edge_density": round(barcode_edge_density, 4),
        "barcode_vertical_ratio": round(vertical_ratio, 4),
    }


def _is_strong_template_match(score):
    return (
        score["inliers"] >= MIN_TEMPLATE_INLIERS
        and score["inlier_ratio"] >= MIN_TEMPLATE_INLIER_RATIO
        and score["coverage"] >= MIN_TEMPLATE_COVERAGE
    )


def _classify_cin_image(image, expected_side, card_detected):
    cv2, _ = _load_cv2()
    if expected_side not in SUPPORTED_SIDES:
        raise ValueError(
            f"side must be one of: {', '.join(SUPPORTED_SIDES)}"
        )

    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    detector = cv2.ORB_create(nfeatures=2000, fastThreshold=8)
    image_keypoints, image_descriptors = detector.detectAndCompute(
        grayscale,
        None,
    )
    scores = {
        side: _template_match_score(
            side,
            image_keypoints,
            image_descriptors,
        )
        for side in SUPPORTED_SIDES
    }
    back_layout = _back_layout_score(image)
    sharpness = cv2.Laplacian(grayscale, cv2.CV_64F).var()
    result = {
        "status": "uncertain",
        "expected_side": expected_side,
        "detected_side": None,
        "card_detected": card_detected,
        "feature_count": len(image_keypoints),
        "sharpness": round(float(sharpness), 2),
        "matches": scores,
        "back_layout": back_layout,
    }

    if (
        min(grayscale.shape) < 100
        or len(image_keypoints) < MIN_IMAGE_FEATURES
        or sharpness < MIN_IMAGE_SHARPNESS
    ):
        return result

    strong_sides = [
        side for side, score in scores.items()
        if _is_strong_template_match(score)
    ]
    if back_layout["detected"] and "back" not in strong_sides:
        strong_sides.append("back")
    if not strong_sides:
        result["status"] = "unrelated"
        return result

    if len(strong_sides) == 2:
        ranked_sides = sorted(
            strong_sides,
            key=lambda side: (
                scores[side]["inliers"]
                * scores[side]["inlier_ratio"]
            ),
            reverse=True,
        )
        best_side, second_side = ranked_sides
        best_score = (
            scores[best_side]["inliers"]
            * scores[best_side]["inlier_ratio"]
        )
        second_score = (
            scores[second_side]["inliers"]
            * scores[second_side]["inlier_ratio"]
        )
        if best_score < second_score * 1.5:
            return result
    else:
        best_side = strong_sides[0]

    result["detected_side"] = best_side
    result["status"] = (
        "valid" if best_side == expected_side else "wrong_side"
    )
    return result


def _prepare_cin_image(source, side):
    if side not in SUPPORTED_SIDES:
        raise ValueError(f"side must be one of: {', '.join(SUPPORTED_SIDES)}")

    image = _read_image(source)
    image, card_detected = _detect_and_rectify(image)
    classification = _classify_cin_image(image, side, card_detected)
    if classification["status"] != "valid":
        if classification["status"] == "wrong_side":
            message = (
                f"The uploaded image appears to show the CIN "
                f"{classification['detected_side']} side, not the expected "
                f"{side} side. Upload each image into its matching field."
            )
        elif classification["status"] == "unrelated":
            message = (
                "The uploaded image does not match either supplied Tunisian "
                "CIN reference. Upload a clear image of the correct CIN side."
            )
        else:
            message = (
                "The CIN image is too unclear to classify reliably. Upload a "
                "sharper, well-lit image showing the full card."
            )
        raise CINImageValidationError(
            classification["status"],
            message,
        )
    if side == "front" and not card_detected:
        aligned_image = _align_image_to_template(image, side)
        if aligned_image is not None:
            image = aligned_image
            classification = {
                **classification,
                "number_region_alignment": "template_homography",
            }
    return PreparedCINImage(
        image=image,
        card_detected=card_detected,
        classification=classification,
    )


def _enhance_image(image, side):
    cv2, _ = _load_cv2()
    if side == "front":
        return cv2.fastNlMeansDenoisingColored(
            image,
            None,
            5,
            5,
            7,
            21,
        ), "denoise_color"

    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    grayscale = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8),
    ).apply(grayscale)
    return cv2.cvtColor(grayscale, cv2.COLOR_GRAY2BGR), "clahe_grayscale"


def _new_ocr_engine():
    try:
        from paddleocr import PaddleOCR
    except ImportError as exc:
        raise CINOCRDependencyError(
            "CIN OCR requires PaddleOCR and the PaddlePaddle runtime. "
            "Install the OCR requirements with a Python version supported "
            "by PaddlePaddle."
        ) from exc

    return PaddleOCR(
        lang="ar",
        ocr_version="PP-OCRv3",
        use_angle_cls=True,
        use_gpu=False,
        show_log=False,
    )


def _run_ocr(engine, image):
    result = engine.ocr(image, cls=True)
    if not result or not result[0]:
        return []

    detections = []
    for item in result[0]:
        if not item or len(item) < 2:
            continue
        polygon, recognition = item[0], item[1]
        if not recognition or len(recognition) < 2:
            continue
        text, confidence = recognition[0], float(recognition[1])
        if not str(text).strip():
            continue
        detections.append(OCRDetection(
            text=str(text).strip(),
            confidence=confidence,
            polygon=[[float(x), float(y)] for x, y in polygon],
        ))
    return detections


def _scale_detections(detections, source_width, source_height, width, height):
    scale_x = width / source_width
    scale_y = height / source_height
    return [
        OCRDetection(
            text=detection.text,
            confidence=detection.confidence,
            polygon=[
                [x * scale_x, y * scale_y]
                for x, y in detection.polygon
            ],
        )
        for detection in detections
    ]


def _box(polygon):
    xs = [point[0] for point in polygon]
    ys = [point[1] for point in polygon]
    return min(xs), min(ys), max(xs), max(ys)


def _normalized_polygon(polygon, width, height):
    return [
        [
            round(min(max(x / width, 0.0), 1.0), 6),
            round(min(max(y / height, 0.0), 1.0), 6),
        ]
        for x, y in polygon
    ]


def _contains_label(text, aliases):
    normalized_text = "".join(_normalize_label(text).split())
    variants = (normalized_text, normalized_text[::-1])
    for alias in aliases:
        normalized_alias = "".join(_normalize_label(alias).split())
        if any(normalized_alias in variant for variant in variants):
            return True
        if len(normalized_alias) >= 5 and any(
            abs(len(variant) - len(normalized_alias)) <= 2
            and SequenceMatcher(
                None,
                normalized_alias,
                variant,
            ).ratio() >= 0.82
            for variant in variants
        ):
            return True
    return False


def _label_detections(side, detections):
    matches = {}
    for field_name, aliases in FIELD_LABELS[side].items():
        candidates = [
            detection for detection in detections
            if _contains_label(detection.text, aliases)
        ]
        if candidates:
            matches[field_name] = max(
                candidates,
                key=lambda detection: detection.confidence,
            )
    return matches


def _label_quality(side, labels):
    quality = 0.0
    for field_name, detection in labels.items():
        text = "".join(_normalize_label(detection.text).split())
        variants = (text, text[::-1])
        alias_scores = []
        for alias in FIELD_LABELS[side][field_name]:
            normalized_alias = "".join(_normalize_label(alias).split())
            for variant in variants:
                alias_scores.append(
                    1.0
                    if normalized_alias in variant
                    else SequenceMatcher(
                        None,
                        normalized_alias,
                        variant,
                    ).ratio()
                )
        quality += max(alias_scores, default=0.0)
    return quality


def _hint_distance(detection, hint, width, height):
    if hint is None:
        return 0.0
    x, y, hint_width, hint_height = hint
    hint_center = (
        (x + hint_width / 2) * width,
        (y + hint_height / 2) * height,
    )
    left, top, right, bottom = _box(detection.polygon)
    detection_center = ((left + right) / 2, (top + bottom) / 2)
    return (
        ((detection_center[0] - hint_center[0]) / width) ** 2
        + ((detection_center[1] - hint_center[1]) / height) ** 2
    )


def _field_value(
    side,
    field_name,
    label_detection,
    detections,
    width,
    height,
    layout_hints,
):
    aliases = FIELD_LABELS[side][field_name]
    label_left, label_top, label_right, label_bottom = _box(
        label_detection.polygon
    )
    label_center_y = (label_top + label_bottom) / 2
    label_height = max(label_bottom - label_top, 1)
    nearby = []

    if label_detection.confidence < MIN_FIELD_CONFIDENCE:
        return _field_result(
            None,
            label_detection,
            "low_confidence",
            "The field label is below the confidence threshold.",
            width,
            height,
            label_detection,
        )

    for candidate in detections:
        if candidate is label_detection:
            continue
        if _contains_label(candidate.text, aliases):
            continue
        if any(
            _contains_label(candidate.text, label_aliases)
            for fields in FIELD_LABELS.values()
            for label_aliases in fields.values()
        ):
            continue
        left, top, right, bottom = _box(candidate.polygon)
        candidate_height = max(bottom - top, 1)
        vertical_overlap = max(
            min(label_bottom, bottom) - max(label_top, top),
            0,
        )
        if vertical_overlap / min(label_height, candidate_height) < 0.5:
            continue
        center_y = (top + bottom) / 2
        vertical_distance = abs(center_y - label_center_y)

        # On these references the value area is to the left of the Arabic label.
        horizontal_gap = max(label_left - right, 0)
        if horizontal_gap > max(width * 0.12, label_height * 3):
            continue
        if (left + right) / 2 >= label_left:
            continue
        nearby.append((
            vertical_distance / max(height, 1)
            + horizontal_gap / max(width, 1)
            + _hint_distance(
                candidate,
                layout_hints.get(field_name),
                width,
                height,
            ),
            candidate,
        ))

    if not nearby:
        return _field_result(
            None,
            None,
            "unreadable",
            "The field label was detected, but no adjacent value was clear.",
            width,
            height,
            label_detection,
        )

    _, candidate = min(nearby, key=lambda pair: pair[0])
    if candidate.confidence < MIN_FIELD_CONFIDENCE:
        return _field_result(
            None,
            candidate,
            "low_confidence",
            "The adjacent OCR result is below the confidence threshold.",
            width,
            height,
            label_detection,
        )
    return _field_result(
        candidate.text,
        candidate,
        "extracted",
        None,
        width,
        height,
        label_detection,
    )


def _field_result(
    value,
    detection,
    status,
    message,
    width,
    height,
    label_detection=None,
):
    return {
        "value": value,
        "confidence": (
            round(detection.confidence, 4)
            if detection is not None
            else None
        ),
        "label": (
            {
                "value": label_detection.text,
                "confidence": round(label_detection.confidence, 4),
                "polygon": _normalized_polygon(
                    label_detection.polygon,
                    width,
                    height,
                ),
            }
            if label_detection is not None
            else None
        ),
        "polygon": (
            _normalized_polygon(detection.polygon, width, height)
            if detection is not None
            else None
        ),
        "status": status,
        "message": message,
    }


def _digit_candidates(detections, width, height):
    candidates = []
    for detection in detections:
        left, top, right, bottom = _box(detection.polygon)
        region_left, region_top, region_right, region_bottom = (
            CIN_NUMBER_REGION[0] * width,
            CIN_NUMBER_REGION[1] * height,
            CIN_NUMBER_REGION[2] * width,
            CIN_NUMBER_REGION[3] * height,
        )
        detection_area = max(right - left, 1) * max(bottom - top, 1)
        overlap_width = max(
            min(right, region_right) - max(left, region_left),
            0,
        )
        overlap_height = max(
            min(bottom, region_bottom) - max(top, region_top),
            0,
        )
        center_x = (left + right) / 2
        center_y = (top + bottom) / 2
        if (
            not region_left <= center_x <= region_right
            or not region_top <= center_y <= region_bottom
            or overlap_width * overlap_height / detection_area < 0.5
        ):
            continue
        normalized = detection.text.translate(ARABIC_DIGITS)
        matches = list(re.finditer(r"(?<!\d)\d{8}(?!\d)", normalized))
        if not matches and re.fullmatch(r"[\d\s]+", normalized.strip()):
            collapsed = re.sub(r"\s+", "", normalized)
            if len(collapsed) == 8:
                matches = list(re.finditer(r"^\d{8}$", collapsed))
        for match in matches:
            candidates.append((match.group(), detection))
    return candidates


def _extract_fields(
    side,
    detections,
    width,
    height,
    layout_hints=None,
    cin_region_aligned=True,
):
    layout_hints = layout_hints or {}
    labels = _label_detections(side, detections)
    fields = {}

    for field_name in FIELD_LABELS[side]:
        label_detection = labels.get(field_name)
        if label_detection is None:
            fields[field_name] = _field_result(
                None,
                None,
                "label_not_found",
                "The reference label was not detected confidently.",
                width,
                height,
            )
        else:
            fields[field_name] = _field_value(
                side,
                field_name,
                label_detection,
                detections,
                width,
                height,
                layout_hints,
            )

    for field_name in UNCONFIRMED_FIELDS[side]:
        fields[field_name] = _field_result(
            None,
            None,
            "layout_unconfirmed",
            "No reliable field label or region is confirmed for this field.",
            width,
            height,
        )

    if side == "front" and cin_region_aligned:
        cin_candidates = _digit_candidates(detections, width, height)
        unique_numbers = {value for value, _ in cin_candidates}
        if len(unique_numbers) == 1:
            value = next(iter(unique_numbers))
            detection = max(
                (
                    detection for candidate, detection in cin_candidates
                    if candidate == value
                ),
                key=lambda candidate: candidate.confidence,
            )
            if detection.confidence >= MIN_FIELD_CONFIDENCE:
                fields["cin_number"] = _field_result(
                    value,
                    detection,
                    "extracted",
                    None,
                    width,
                    height,
                )
            else:
                fields["cin_number"] = _field_result(
                    None,
                    detection,
                    "low_confidence",
                    "The eight-digit candidate is below the confidence threshold.",
                    width,
                    height,
                )
        elif len(unique_numbers) > 1:
            fields["cin_number"] = _field_result(
                None,
                None,
                "ambiguous",
                "More than one distinct eight-digit candidate was detected in the CIN number region.",
                width,
                height,
            )
            fields["cin_number"]["candidate_values"] = sorted(unique_numbers)
        else:
            fields["cin_number"] = _field_result(
                None,
                None,
                "not_found",
                "No reliable eight-digit number was detected in the CIN number region.",
                width,
                height,
            )
    else:
        status = (
            "not_applicable"
            if side == "back"
            else "not_found"
        )
        message = (
            "The CIN number is extracted from the front side only."
            if side == "back"
            else "The front image could not be aligned to the CIN layout."
        )
        fields["cin_number"] = _field_result(
            None,
            None,
            status,
            message,
            width,
            height,
        )
    return fields


def _orientation_score(side, detections, image_height=None):
    labels = _label_detections(side, detections)
    score = sum(detection.confidence for detection in detections)
    if not detections:
        return (0, 0.0, score)

    image_height = image_height or max(
        point[1]
        for detection in detections
        for point in detection.polygon
    )

    if side == "front":
        score += sum(
            detection.confidence * 1.5
            for detection in detections
            if sum(point[1] for point in detection.polygon)
            / len(detection.polygon)
            < image_height * 0.35
        )
    else:
        score += sum(
            detection.confidence * 1.5
            for detection in labels.values()
            if sum(point[1] for point in detection.polygon)
            / len(detection.polygon)
            < image_height * 0.45
        )
    return len(labels), _label_quality(side, labels), score


def recognize_cin(
    source,
    side,
    ocr_engine=None,
    layout_hints=None,
    prepared_image=None,
):
    """Recognize one card side and return OCR evidence without registry checks."""
    if side not in SUPPORTED_SIDES:
        raise ValueError(f"side must be one of: {', '.join(SUPPORTED_SIDES)}")

    _, np = _load_cv2()
    prepared_image = prepared_image or _prepare_cin_image(source, side)
    image = prepared_image.image
    card_detected = prepared_image.card_detected
    enhanced_image, variant_name = _enhance_image(image, side)
    engine = ocr_engine or _new_ocr_engine()

    best = None
    for rotation in (0, 90, 180, 270):
        output_image = np.rot90(
            enhanced_image,
            k=rotation // 90,
        ).copy()
        for candidate_name, candidate_image in (
            (variant_name, enhanced_image),
            ("original", image),
        ):
            rotated = np.rot90(
                candidate_image,
                k=rotation // 90,
            ).copy()
            detections = _run_ocr(engine, rotated)
            detections = _scale_detections(
                detections,
                rotated.shape[1],
                rotated.shape[0],
                output_image.shape[1],
                output_image.shape[0],
            )
            score = _orientation_score(
                side,
                detections,
                image_height=output_image.shape[0],
            )
            if best is None or score > best[0]:
                best = (
                    score,
                    rotation,
                    output_image,
                    detections,
                    candidate_name,
                )

    _, rotation, canonical_image, detections, variant_name = best
    height, width = canonical_image.shape[:2]
    fields = _extract_fields(
        side,
        detections,
        width,
        height,
        layout_hints=layout_hints,
        cin_region_aligned=(
            card_detected
            or prepared_image.classification.get(
                "number_region_alignment"
            ) == "template_homography"
        ),
    )
    extracted_count = sum(
        field["status"] == "extracted"
        for field in fields.values()
    )
    return {
        "schema_version": "1.0",
        "side": side,
        "status": "extracted" if extracted_count else "manual_review",
        "image": {
            "width": width,
            "height": height,
            "card_detected": card_detected,
            "classification": prepared_image.classification,
            "geometry": (
                "perspective_corrected"
                if card_detected
                else (
                    "template_aligned"
                    if prepared_image.classification.get(
                        "number_region_alignment"
                    ) == "template_homography"
                    else "enhanced_full_frame_fallback"
                )
            ),
            "ocr_variant": variant_name,
            "rotation_degrees": rotation,
            "coordinates": "normalized to the processed, oriented image",
        },
        "fields": fields,
        "detected_text": [
            {
                "text": detection.text,
                "confidence": round(detection.confidence, 4),
                "polygon": _normalized_polygon(
                    detection.polygon,
                    width,
                    height,
                ),
            }
            for detection in detections
        ],
        "notice": (
            "OCR output only; it does not establish document authenticity, "
            "identity, registry matching, or service eligibility."
        ),
    }, canonical_image
