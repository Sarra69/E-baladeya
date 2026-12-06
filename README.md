# E-Baladiya frontend

A Django-template frontend for a Tunisian civic-tech administration platform.

## Structure

- `templates/base.html` - shared document shell and asset loading
- `templates/components/` - navbar, footer, and status badge partials
- `templates/home.html` - public homepage
- `templates/services.html` and `service_detail.html` - service catalogue
- `templates/dashboard.html` - citizen dashboard
- `templates/application_create.html`, `document_upload.html`, `verification_result.html`, `application_detail.html` - request flow
- `templates/employee_dashboard.html`, `employee_application_detail.html` - administration workspace
- `templates/analytics.html` - decision-support view
- `templates/login.html`, `register.html` - authentication screens
- `static/css/style.css` - public design system
- `static/css/app-shell.css` - authenticated and operational layouts
- `static/js/app.js` - small progressive-enhancement hooks

## URL names expected by the templates

`home`, `services`, `service_detail`, `dashboard`, `application_create`, `document_upload`, `verification_result`, `application_detail`, `employee_dashboard`, `employee_application_detail`, `analytics`, `login`, and `register`.

The project was scaffolded into this folder because the workspace did not contain an existing Django project or `manage.py`. Add the templates and static directories to the Django settings and connect the named views when wiring the backend.

## Simulated civil registry

The civil registry is a separate, fictional dataset and is not connected to
Tunisian government records. After applying migrations, populate or refresh
its connected 20-person example dataset with:

```powershell
python manage.py migrate
python manage.py seed_civil_registry
```

The seed command is safe to rerun. It creates fictional citizens, parent-child
and spouse relationships, and registered birth, death, and marriage records.

## CIN upload for certificate extracts

Birth, death, and marriage certificate extract requests require two image
uploads: the front and back sides of the same CIN. Both are required and
attached to the same application; they are not treated as separate identity
documents. JPG, JPEG, and PNG are accepted, with previews available before
submission. OCR processes each side using its corresponding layout. The CIN
is read only from the normalized front-side region directly below the national
identity card heading. If boundary detection cannot rectify the card,
masked-template ORB matches and a RANSAC homography align the front image to
reference coordinates before number extraction. Eight-digit numbers elsewhere
on the front and all numbers on the back are excluded from identity matching.
The back is still OCR-processed for its configured personal-information
fields. Unreadable or ambiguous results, and CIN numbers absent from the
simulated registry, are retained for manual review rather than rejected as bad
images. OCR alone does not confirm identity or approve a request. No separate
civil-status document upload is requested; certificate details come from the
simulated civil registry.
Submitting both images starts verification immediately. The application must
run in the configured Python environment with PaddlePaddle and PaddleOCR
installed for automatic OCR; otherwise the request is routed to manual review.

### Certificate request steps

For a civil-status certificate request, the five-step tracker means:

1. **Service** — choose the certificate service.
2. **Documents** — upload the required CIN front and back images.
3. **Verification** — OCR and registry identity, civil-status, and eligibility
   checks run. A certificate is prepared only when the checks pass; this page
   shows the results and links to review, not the download.
4. **Review** — confirm the matched registry subject, birth details, image
   versions, and prepared certificate reference.
5. **Complete** — see the final completed request and download the generated
   certificate, with its public prototype QR status link.

The review and completion pages are bound to the signed-in owner's application.
Requests that have not passed verification cannot advance to those steps.

## CIN OCR preview (experimental)

Before OCR, certificate uploads are checked against sanitized Tunisian CIN
front and back references using ORB features, ratio-filtered matches, and a
RANSAC homography. Personal names, numbers, portrait, fingerprint, and barcode
regions are masked in the references and excluded from template feature
matching. The back side also requires coarse texture and vertical-stripe layout
evidence in the expected fingerprint and barcode areas; it does not compare or
decode either feature. Each image must match the side selected by its upload
field. Clearly unrelated or wrong-side images are rejected; low-quality or
ambiguous matches require manual review. This validates approximate layout,
not official authenticity, and is not a trained image classifier. Sanitized
reference assets and masks live under `core/assets/cin_templates/` and are not
served as public static files.

The optional CIN OCR tool processes front and back as separate images. It uses
OpenCV to rectify and preprocess each side separately and PaddleOCR's Arabic
PP-OCRv3 model to detect printed text. This model produced Arabic in the
expected character order on the supplied references; PP-OCRv4 did not.
Front preprocessing uses mild color denoising; back preprocessing uses
grayscale CLAHE. Adaptive thresholding and 2x upscaling were tested but reduced
recognition on those references. OCR output is evidence only; it is not
document-authenticity verification, citizen matching, or service-eligibility
logic. Unconfirmed lineage fields and unreadable values remain null. The
pinned PaddleOCR 2.x / PaddlePaddle 2.x combination is tested with Python 3.12
on Windows.

Install the OCR dependencies from `requirements.txt`, then run each side
independently:

```powershell
python manage.py recognize_cin --image "C:\path\to\front.png" --side front
python manage.py recognize_cin --image "C:\path\to\back.png" --side back
```

The command writes JSON, an annotated image with numbered detection boxes,
and an HTML preview that pairs each number with the detected text and OCR
confidence under `private_media/cin_ocr_output/` by default. Coordinates are
normalized to the corrected, oriented image.
Optional per-side normalized `[x, y, width, height]` hints can be provided in a
JSON file using `--layout-hints`; label and neighboring-text association remain
the primary field-mapping signal.

## Birth certificate prototype PDF and QR verification

After identity, birth-record, and eligibility checks pass, the birth
certificate workflow stores a generated PDF in private media storage and
associates it with the application, citizen, and registered birth record.
Refreshing a completed request reuses the active generated PDF. Existing
completed birth requests with legacy text files are upgraded on their next
verification-page visit only when their saved identity result still matches
the current active CIN image versions and their valid registered birth record.
Private downloads are restricted to the application owner; uploaded CIN
images remain on their separate private-document endpoints.

The supplied blank form is used only as a field-layout reference. The PDF is
prominently marked `DOCUMENT DE DÉMONSTRATION — NON OFFICIEL` and does not
reproduce government emblems, seals, signatures, or the template's printed
2D-DOC. Its QR code contains a random-token URL for the public status page,
which exposes only the certificate reference, type, issue date, and current
status. A superuser can revoke a generated certificate from the admin action;
deleted files and unknown references verify as unavailable.

Set `PUBLIC_BASE_URL` to the externally reachable application origin when
deploying so QR codes do not point to a local development address. Arabic
labels are shaped with `arabic-reshaper` and `python-bidi`; set
`ARABIC_FONT_PATH` to an Arabic-capable TTF font available to the server
(Windows defaults to Arial; common DejaVu/Noto paths are also checked). Registry
fields that are not stored, such as nationality, informant, and registrar
details, are printed as unavailable rather than inferred.
