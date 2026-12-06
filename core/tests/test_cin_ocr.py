from unittest.mock import patch

import cv2
import numpy as np
from django.test import SimpleTestCase

from core.cin_ocr import (
    CINImageValidationError,
    CIN_NUMBER_REGION,
    CIN_TEMPLATE_MASK_PATHS,
    CIN_TEMPLATE_PATHS,
    FIELD_LABELS,
    OCRDetection,
    _back_layout_score,
    _align_image_to_template,
    _classify_cin_image,
    _detect_and_rectify,
    _enhance_image,
    _extract_fields,
    _label_detections,
    _new_ocr_engine,
    _orientation_score,
    _prepare_cin_image,
    _read_image,
    _scale_detections,
    _template_features,
    _template_match_score,
)
from core.management.commands.recognize_cin import Command


class CINOCRFieldExtractionTests(SimpleTestCase):

    @staticmethod
    def detection(text, confidence, x1, y1, x2, y2):
        return OCRDetection(
            text=text,
            confidence=confidence,
            polygon=[
                [x1, y1],
                [x2, y1],
                [x2, y2],
                [x1, y2],
            ],
        )

    def test_front_labels_associate_adjacent_values_without_cin_prefix(self):
        detections = [
            self.detection("اللقب", 0.95, 800, 100, 900, 130),
            self.detection("بن سالم", 0.92, 580, 100, 780, 130),
            self.detection("الاسم", 0.91, 800, 160, 900, 190),
            self.detection("مريم", 0.89, 680, 160, 780, 190),
            self.detection("12345678", 0.96, 380, 150, 520, 180),
        ]

        fields = _extract_fields("front", detections, 1000, 500)

        self.assertEqual(fields["family_name"]["value"], "بن سالم")
        self.assertEqual(fields["first_name"]["value"], "مريم")
        self.assertEqual(fields["cin_number"]["value"], "12345678")
        self.assertEqual(fields["date_of_birth"]["value"], None)
        self.assertEqual(
            fields["father_lineage"]["status"],
            "layout_unconfirmed",
        )

    def test_back_layout_extracts_fields_independently(self):
        detections = [
            self.detection("اسم ولقب الأم", 0.94, 800, 80, 980, 115),
            self.detection("سعاد بن علي", 0.91, 500, 80, 770, 115),
            self.detection("المهنة", 0.92, 800, 140, 900, 175),
            self.detection("معلمة", 0.88, 600, 140, 770, 175),
            self.detection("العنوان", 0.93, 800, 200, 900, 235),
            self.detection("تونس", 0.87, 690, 200, 770, 235),
            self.detection("GS", 0.90, 200, 340, 250, 370),
            self.detection("A", 0.88, 150, 340, 190, 370),
            self.detection("Rh", 0.91, 350, 340, 400, 370),
            self.detection("+", 0.86, 300, 340, 335, 370),
        ]

        fields = _extract_fields("back", detections, 1000, 500)

        self.assertEqual(fields["mother_name"]["value"], "سعاد بن علي")
        self.assertEqual(fields["profession"]["value"], "معلمة")
        self.assertEqual(fields["address"]["value"], "تونس")
        self.assertEqual(
            fields["blood_group_abo"]["value"],
            "A",
        )
        self.assertEqual(
            fields["blood_group_rh"]["value"],
            "+",
        )
        self.assertNotIn("family_name", fields)
        self.assertIsNotNone(fields["mother_name"]["label"])

    def test_unreadable_or_ambiguous_values_remain_null(self):
        detections = [
            self.detection("اللقب", 0.96, 800, 100, 900, 130),
            self.detection("12345678", 0.97, 350, 150, 490, 180),
            self.detection("87654321", 0.95, 510, 150, 650, 180),
        ]

        fields = _extract_fields("front", detections, 1000, 500)

        self.assertIsNone(fields["family_name"]["value"])
        self.assertEqual(fields["family_name"]["status"], "unreadable")
        self.assertIsNone(fields["cin_number"]["value"])
        self.assertEqual(fields["cin_number"]["status"], "ambiguous")
        self.assertEqual(
            fields["cin_number"]["candidate_values"],
            ["12345678", "87654321"],
        )

    def test_value_from_next_row_is_not_assigned_to_mother_name(self):
        detections = [
            self.detection("اسم ولقب الأم", 0.94, 780, 60, 960, 105),
            self.detection("ةتملا", 0.87, 590, 116, 660, 155),
        ]

        fields = _extract_fields("back", detections, 990, 540)

        self.assertIsNone(fields["mother_name"]["value"])
        self.assertEqual(fields["mother_name"]["status"], "unreadable")

    def test_layout_hints_are_optional_additional_guidance(self):
        detections = [
            self.detection("الاسم", 0.95, 800, 160, 900, 190),
            self.detection("مريم", 0.88, 600, 160, 710, 190),
        ]
        fields = _extract_fields(
            "front",
            detections,
            1000,
            500,
            layout_hints={"first_name": [0.58, 0.30, 0.15, 0.08]},
        )

        self.assertEqual(fields["first_name"]["value"], "مريم")
        self.assertEqual(
            set(FIELD_LABELS),
            {"front", "back"},
        )

    def test_front_cin_number_is_normalized_from_arabic_indic_digits(self):
        detections = [
            self.detection("١٢٣٤٥٦٧٨", 0.94, 380, 150, 520, 180),
        ]

        fields = _extract_fields("front", detections, 1000, 500)

        self.assertEqual(fields["cin_number"]["value"], "12345678")

    def test_front_cin_number_is_normalized_from_persian_digits(self):
        detections = [
            self.detection("۱۲۳۴۵۶۷۸", 0.94, 380, 150, 520, 180),
        ]

        fields = _extract_fields("front", detections, 1000, 500)

        self.assertEqual(fields["cin_number"]["value"], "12345678")

    def test_eight_digits_elsewhere_on_front_are_not_cin_candidates(self):
        detections = [
            self.detection("87654321", 0.98, 100, 380, 240, 410),
        ]

        fields = _extract_fields("front", detections, 1000, 500)

        self.assertIsNone(fields["cin_number"]["value"])
        self.assertEqual(fields["cin_number"]["status"], "not_found")

    def test_front_cin_number_requires_card_or_template_alignment(self):
        detections = [
            self.detection("12345678", 0.98, 380, 150, 520, 180),
        ]

        fields = _extract_fields(
            "front",
            detections,
            1000,
            500,
            cin_region_aligned=False,
        )

        self.assertIsNone(fields["cin_number"]["value"])
        self.assertEqual(fields["cin_number"]["status"], "not_found")

    def test_back_side_number_is_not_a_cin_candidate(self):
        detections = [
            self.detection("87654321", 0.98, 380, 150, 520, 180),
        ]

        fields = _extract_fields("back", detections, 1000, 500)

        self.assertEqual(
            fields["cin_number"]["status"],
            "not_applicable",
        )
        self.assertIsNone(fields["cin_number"]["value"])

    def test_front_cin_candidates_must_be_inside_the_configured_region(self):
        left, top, right, bottom = CIN_NUMBER_REGION

        self.assertLess(left, 0.4)
        self.assertGreater(right, 0.6)
        self.assertLess(top, 0.4)
        self.assertGreater(bottom, 0.35)

    def test_low_confidence_front_number_requires_manual_review(self):
        detections = [
            self.detection("12345678", 0.40, 380, 150, 520, 180),
        ]

        fields = _extract_fields("front", detections, 1000, 500)

        self.assertIsNone(fields["cin_number"]["value"])
        self.assertEqual(
            fields["cin_number"]["status"],
            "low_confidence",
        )

    def test_arabic_labels_match_reversed_ocr_and_minor_recognition_errors(self):
        detections = [
            self.detection("مألا بقلو مسا", 0.88, 700, 50, 950, 85),
            self.detection("ةنهلا", 0.76, 650, 100, 750, 130),
            self.detection("ناونعلا", 0.96, 650, 160, 750, 190),
        ]

        labels = _label_detections("back", detections)

        self.assertIn("mother_name", labels)
        self.assertIn("profession", labels)
        self.assertIn("address", labels)

    def test_partial_date_label_matches_without_extracting_a_value(self):
        detections = [
            self.detection("قايع الولادة", 0.80, 800, 300, 970, 340),
        ]

        fields = _extract_fields("front", detections, 1000, 500)

        self.assertEqual(
            fields["date_of_birth"]["label"]["value"],
            "قايع الولادة",
        )
        self.assertIsNone(fields["date_of_birth"]["value"])
        self.assertEqual(fields["date_of_birth"]["status"], "unreadable")

    def test_front_rotation_score_prefers_confirmed_header_at_top(self):
        header_at_top = [
            self.detection("ةقاطب", 0.92, 250, 20, 350, 60),
            self.detection("ةينطسولايغتلا", 0.84, 220, 65, 500, 110),
        ]
        header_at_bottom = [
            self.detection("ةقاطب", 0.92, 250, 440, 350, 480),
            self.detection("ةينطسولايغتلا", 0.84, 220, 390, 500, 435),
        ]

        self.assertGreater(
            _orientation_score("front", header_at_top, image_height=500),
            _orientation_score(
                "front",
                header_at_bottom,
                image_height=500,
            ),
        )

    def test_exact_arabic_label_beats_higher_confidence_misspelling(self):
        exact = [self.detection("اسم ولقب الأم", 0.70, 800, 50, 980, 85)]
        misspelled = [self.detection("اسم ونقب الأم", 0.95, 800, 50, 980, 85)]

        self.assertGreater(
            _orientation_score("back", exact, image_height=500),
            _orientation_score("back", misspelled, image_height=500),
        )

    def test_preview_pairs_arabic_text_with_numbered_box(self):
        result = {
            "side": "back",
            "image": {"rotation_degrees": 90},
            "detected_text": [{
                "text": "اسم ولقب الأم",
                "confidence": 0.93,
                "polygon": [[0.1, 0.2], [0.2, 0.2], [0.2, 0.3], [0.1, 0.3]],
            }],
        }

        preview = Command._preview_html(result, "cin_back_annotated.png")

        self.assertIn("cin_back_annotated.png", preview)
        self.assertIn("اسم ولقب الأم", preview)
        self.assertIn("<td>1</td>", preview)
        self.assertIn("0.930", preview)

    def test_layout_hints_reject_boxes_outside_normalized_image(self):
        with self.assertRaises(ValueError):
            Command._validate_hints({
                "address": [0.8, 0.2, 0.3, 0.1],
            })

    def test_scaled_variant_boxes_keep_relative_coordinates(self):
        detection = self.detection("text", 0.9, 10, 20, 30, 40)

        scaled = _scale_detections([detection], 100, 100, 200, 300)

        self.assertEqual(
            scaled[0].polygon,
            [[20, 60], [60, 60], [60, 120], [20, 120]],
        )

    def test_front_and_back_preprocessing_preserve_source_dimensions(self):
        image = np.full((120, 240, 3), 225, dtype=np.uint8)

        front, front_variant = _enhance_image(image, "front")
        back, back_variant = _enhance_image(image, "back")

        self.assertEqual(front_variant, "denoise_color")
        self.assertEqual(back_variant, "clahe_grayscale")
        self.assertEqual(front.shape, image.shape)
        self.assertEqual(back.shape, image.shape)

    def test_engine_uses_arabic_pp_ocr_v3(self):
        with patch("paddleocr.PaddleOCR") as paddle_ocr:
            _new_ocr_engine()

        self.assertEqual(
            paddle_ocr.call_args.kwargs["ocr_version"],
            "PP-OCRv3",
        )

    def test_perspective_skewed_card_is_rectified(self):
        image = np.full((400, 600, 3), 255, dtype=np.uint8)
        corners = np.array(
            [[110, 50], [500, 85], [465, 345], [75, 305]],
            dtype=np.int32,
        )
        cv2.fillConvexPoly(image, corners, (210, 220, 235))
        cv2.polylines(
            image,
            [corners],
            isClosed=True,
            color=(20, 20, 20),
            thickness=5,
        )

        rectified, detected = _detect_and_rectify(image)

        self.assertTrue(detected)
        self.assertGreater(rectified.shape[1], rectified.shape[0])
        self.assertGreater(rectified.shape[1], 350)

    def test_front_template_alignment_maps_a_photo_to_template_coordinates(self):
        image = _read_image(CIN_TEMPLATE_PATHS["front"])

        aligned = _align_image_to_template(image, "front")

        self.assertIsNotNone(aligned)
        self.assertEqual(
            aligned.shape[:2],
            _read_image(CIN_TEMPLATE_PATHS["front"]).shape[:2],
        )


class CINCITemplateClassificationTests(SimpleTestCase):

    def test_sanitized_templates_have_matching_feature_masks(self):
        for side, path in CIN_TEMPLATE_PATHS.items():
            with self.subTest(side=side):
                template = _read_image(path)
                mask = cv2.imread(
                    str(CIN_TEMPLATE_MASK_PATHS[side]),
                    cv2.IMREAD_GRAYSCALE,
                )

                self.assertIsNotNone(mask)
                self.assertEqual(mask.shape, template.shape[:2])
                self.assertGreater(
                    int(np.count_nonzero(mask == 0)),
                    mask.size // 4,
                )
                self.assertLess(
                    int(np.count_nonzero(mask == 0)),
                    mask.size,
                )

    def test_reference_images_classify_their_expected_sides(self):
        for side, path in CIN_TEMPLATE_PATHS.items():
            with self.subTest(side=side):
                image = _read_image(path)

                result = _classify_cin_image(image, side, False)

                self.assertEqual(result["status"], "valid")
                self.assertEqual(result["detected_side"], side)

    def test_back_layout_uses_fingerprint_and_barcode_positions(self):
        image = np.full((330, 530, 3), 225, dtype=np.uint8)
        for radius in range(10, 76, 8):
            cv2.ellipse(
                image,
                (440, 150),
                (radius, radius + 12),
                0,
                0,
                310,
                (35, 35, 35),
                2,
            )
        for x in range(118, 414, 6):
            cv2.line(
                image,
                (x, 265),
                (x, 326),
                (15, 15, 15),
                2 if x % 4 else 4,
            )

        result = _back_layout_score(image)

        self.assertTrue(result["detected"])
        self.assertGreaterEqual(
            result["fingerprint_edge_density"],
            0.12,
        )
        self.assertGreaterEqual(
            result["barcode_vertical_ratio"],
            1.15,
        )

    def test_degenerate_homography_is_reported_without_crashing(self):
        _, template_keypoints, template_descriptors = _template_features(
            "front"
        )

        def no_inliers(template_points, image_points, method, threshold):
            return None, np.zeros(
                (len(template_points), 1),
                dtype=np.uint8,
            )

        with patch("cv2.findHomography", side_effect=no_inliers):
            score = _template_match_score(
                "front",
                template_keypoints,
                template_descriptors,
            )

        self.assertGreaterEqual(score["matches"], 4)
        self.assertEqual(score["inliers"], 0)
        self.assertEqual(score["coverage"], 0.0)

    def test_reference_for_opposite_side_is_rejected(self):
        image = _read_image(CIN_TEMPLATE_PATHS["front"])

        result = _classify_cin_image(image, "back", False)

        self.assertEqual(result["status"], "wrong_side")
        self.assertEqual(result["detected_side"], "front")
        with self.assertRaises(CINImageValidationError) as error:
            _prepare_cin_image(CIN_TEMPLATE_PATHS["front"], "back")
        self.assertEqual(error.exception.classification, "wrong_side")

    def test_perspective_and_lighting_changes_preserve_template_match(self):
        image = _read_image(CIN_TEMPLATE_PATHS["front"])
        height, width = image.shape[:2]
        source_corners = np.float32([
            [0, 0],
            [width - 1, 0],
            [width - 1, height - 1],
            [0, height - 1],
        ])
        target_corners = np.float32([
            [120, 100],
            [850, 145],
            [810, 590],
            [90, 545],
        ])
        transform = cv2.getPerspectiveTransform(
            source_corners,
            target_corners,
        )
        canvas = np.full((700, 1000, 3), 245, dtype=np.uint8)
        warped = cv2.warpPerspective(
            image,
            transform,
            (1000, 700),
            dst=canvas,
            borderMode=cv2.BORDER_TRANSPARENT,
        )
        warped = cv2.convertScaleAbs(warped, alpha=0.83, beta=25)

        result = _classify_cin_image(warped, "front", True)

        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["detected_side"], "front")

    def test_unrelated_and_low_quality_images_are_not_accepted(self):
        unrelated = np.random.default_rng(42).integers(
            0,
            256,
            (450, 800, 3),
            dtype=np.uint8,
        )
        cv2.rectangle(
            unrelated,
            (60, 50),
            (740, 400),
            (255, 255, 255),
            6,
        )
        low_quality = np.full((300, 500, 3), 240, dtype=np.uint8)

        unrelated_result = _classify_cin_image(unrelated, "front", True)
        low_quality_result = _classify_cin_image(
            low_quality,
            "front",
            False,
        )

        self.assertEqual(unrelated_result["status"], "unrelated")
        self.assertEqual(low_quality_result["status"], "uncertain")
