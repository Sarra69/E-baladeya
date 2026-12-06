import html
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from core.cin_ocr import (
    CINOCRDependencyError,
    _load_cv2,
    recognize_cin,
)


class Command(BaseCommand):
    help = (
        "Run Arabic OCR on one CIN side and write JSON plus an annotated "
        "visual preview."
    )

    def add_arguments(self, parser):
        parser.add_argument("--image", required=True, help="Local image path.")
        parser.add_argument(
            "--side",
            required=True,
            choices=("front", "back"),
        )
        parser.add_argument(
            "--output-dir",
            default="private_media/cin_ocr_output",
            help="Directory for JSON and visual preview files.",
        )
        parser.add_argument(
            "--layout-hints",
            help=(
                "Optional JSON file mapping field names to normalized "
                "[x, y, width, height] boxes for the selected side."
            ),
        )

    def handle(self, *args, **options):
        image_path = Path(options["image"])
        if not image_path.is_file():
            raise CommandError(f"Image file does not exist: {image_path}")

        layout_hints = {}
        if options["layout_hints"]:
            try:
                hint_document = json.loads(
                    Path(options["layout_hints"]).read_text(
                        encoding="utf-8"
                    )
                )
                layout_hints = hint_document.get(options["side"], {})
                self._validate_hints(layout_hints)
            except (OSError, json.JSONDecodeError, AttributeError) as exc:
                raise CommandError(
                    f"Could not read the layout-hints JSON: {exc}"
                ) from exc
            except ValueError as exc:
                raise CommandError(str(exc)) from exc

        try:
            result, corrected_image = recognize_cin(
                image_path,
                options["side"],
                layout_hints=layout_hints,
            )
        except CINOCRDependencyError as exc:
            raise CommandError(str(exc)) from exc
        except (OSError, ValueError) as exc:
            raise CommandError(f"CIN OCR failed: {exc}") from exc

        output_dir = Path(options["output_dir"])
        output_dir.mkdir(parents=True, exist_ok=True)
        stem = f"cin_{options['side']}"
        json_path = output_dir / f"{stem}.json"
        image_path_out = output_dir / f"{stem}_annotated.png"
        html_path = output_dir / f"{stem}_preview.html"

        self._annotate(corrected_image, result["detected_text"], image_path_out)
        json_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        html_path.write_text(
            self._preview_html(result, image_path_out.name),
            encoding="utf-8",
        )

        self.stdout.write(self.style.SUCCESS(
            f"OCR completed for {options['side']} side.\n"
            f"JSON: {json_path.resolve()}\n"
            f"Image: {image_path_out.resolve()}\n"
            f"Preview: {html_path.resolve()}"
        ))

    @staticmethod
    def _validate_hints(layout_hints):
        if not isinstance(layout_hints, dict):
            raise ValueError("Layout hints for a side must be a JSON object.")
        for field_name, box in layout_hints.items():
            if not isinstance(field_name, str):
                raise ValueError("Layout-hint field names must be strings.")
            if not isinstance(box, list) or len(box) != 4:
                raise ValueError(
                    f"Invalid normalized [x, y, width, height] hint for "
                    f"{field_name!r}."
                )
            if any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value <= 1
                for value in box
            ):
                raise ValueError(
                    f"Invalid normalized [x, y, width, height] hint for "
                    f"{field_name!r}."
                )
            if box[0] + box[2] > 1 or box[1] + box[3] > 1:
                raise ValueError(
                    f"Layout-hint box for {field_name!r} exceeds the image."
                )

    @staticmethod
    def _annotate(image, detections, output_path):
        cv2, np = _load_cv2()
        height, width = image.shape[:2]
        annotated = image.copy()
        for index, detection in enumerate(detections, start=1):
            polygon = [
                (int(point[0] * width), int(point[1] * height))
                for point in detection["polygon"]
            ]
            points = np.array(polygon, dtype="int32")
            cv2.polylines(
                annotated,
                [points],
                isClosed=True,
                color=(0, 180, 255),
                thickness=2,
            )
            anchor_x, anchor_y = polygon[0]
            cv2.putText(
                annotated,
                str(index),
                (anchor_x, max(anchor_y - 4, 14)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 255),
                2,
                cv2.LINE_AA,
            )
        if not cv2.imwrite(str(output_path), annotated):
            raise CommandError(f"Could not write annotated image: {output_path}")

    @staticmethod
    def _preview_html(result, image_filename):
        rows = []
        for index, detection in enumerate(result["detected_text"], start=1):
            rows.append(
                "<tr>"
                f"<td>{index}</td>"
                f"<td dir=\"auto\">{html.escape(detection['text'])}</td>"
                f"<td>{detection['confidence']:.3f}</td>"
                "</tr>"
            )
        image_source = html.escape(image_filename, quote=True)
        return (
            "<!doctype html><html lang=\"ar\"><meta charset=\"utf-8\">"
            "<title>CIN OCR preview</title>"
            "<style>body{font-family:Arial,sans-serif;margin:1.5rem}"
            "img{max-width:100%;height:auto;border:1px solid #999}"
            "table{border-collapse:collapse;margin-top:1rem;width:100%}"
            "td,th{border:1px solid #ccc;padding:.4rem;text-align:start}"
            "</style><h1>CIN OCR preview</h1>"
            f"<p>Side: {html.escape(result['side'])}; "
            f"rotation: {result['image']['rotation_degrees']} degrees</p>"
            f"<img src=\"{image_source}\" alt=\"Detected text boxes\">"
            "<table><thead><tr><th>Box</th><th>Detected text</th>"
            "<th>Confidence</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table></html>"
        )
