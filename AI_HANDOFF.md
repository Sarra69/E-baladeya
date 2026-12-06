# E-Baladiya — AI Development Handoff

Give this file to the next AI together with the project source. It records the
verified local baseline and explains how to continue work safely. It is not a
deployment guide or a guarantee that every workflow has been tested manually.

## Project overview

E-Baladiya is a Django application for a Tunisian municipal-services prototype.
It uses Django templates, SQLite, private media storage, and a single `core`
app. The civil registry data is fictional and must not be presented as
connected to Tunisian government records. Generated certificates are clearly
marked as demonstrations, not official documents.

## Verified baseline (30 November 2026)

The following checks were run in this workspace:

| Check | Result |
|---|---|
| Python | 3.12.10 |
| Django | 5.2.19 |
| `python manage.py check` | Passed; no issues |
| `python manage.py makemigrations --check --dry-run` | Passed; no model changes detected |
| `python manage.py test core` | Passed; 121 tests |
| `python manage.py migrate` | Passed; no migrations pending |
| `python manage.py seed_civil_registry` | Passed; 20 fictional citizens and related civil-status records |
| Local homepage | `http://127.0.0.1:8000/` returned HTTP 200 when checked |

The local development server was started on `127.0.0.1:8000`. This is a
loopback-only address: it works on the machine running the server and is not a
public website link. Re-check the server before relying on it; it may no longer
be running when this handoff is read.

## Implemented areas

These are supported by the current source and/or existing test coverage. Verify
the relevant tests and implementation before extending them.

- Custom email-based Django user, profiles, and citizen/employee role checks.
- Database-backed service catalogue, service requests, required documents,
  uploads, verification results, events, and notifications.
- Authenticated citizen request workflow and employee-protected administration
  pages.
- Private document access/download endpoints with application ownership checks.
- Fictional civil registry and certificate-request checks for birth, death, and
  marriage extracts.
- Front/back CIN upload workflow, OCR-related processing, manual-review
  handling, generated demonstration birth certificate PDFs, and public
  certificate status verification.
- Management commands: `seed_services`, `seed_civil_registry`, and
  `recognize_cin`.

The presence of a page, route, or test does not necessarily mean every edge
case or production deployment behavior has been manually verified.

## Important files

- `manage.py` — Django management entry point.
- `eb_web/settings.py` — environment, database, static/media, email, and
  security settings.
- `eb_web/urls.py`, `core/urls.py` — project and application routes.
- `core/models.py` — users, services, applications, documents, registry,
  verification, events, and generated-document models.
- `core/views.py`, `core/forms.py`, `core/permissions.py` — web behavior and
  access control.
- `core/certificate_workflows.py`, `core/certificate_generation.py`,
  `core/cin_ocr.py` — civil-certificate workflow, PDF/QR generation, and CIN
  image processing.
- `core/tests/` plus `core/test_auth.py` and `core/test_permissions.py` —
  workflow, data-integrity, authentication, and permission tests.
- `templates/`, `static/` — Django HTML templates and frontend assets.
- `requirements.txt` — Python dependencies.
- `README.md`, `BACKEND_IMPLEMENTATION_PLAN.md`, and
  `ICHRAK_EBALADIYA_SETUP_AND_IMPLEMENTATION_GUIDE.md` — project and workflow
  documentation. Some planning documents may describe an earlier project
  state; prefer current code and tests when they conflict.

## Run locally

From the folder containing `manage.py`, using PowerShell:

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Open `http://127.0.0.1:8000/` on the same machine. To initialize or refresh the
fictional civil registry, run:

```powershell
python manage.py seed_civil_registry
```

To run the tests:

```powershell
python manage.py test core
```

Do not run `seed_services` or other data-changing commands without checking
their behavior and confirming that they are needed for the current database.

## Guidance for the next AI

1. Re-read this handoff, `README.md`, and the directly relevant code/tests.
   Treat this document as a dated snapshot, not as instructions that override
   the source.
2. Before editing, identify the requested behavior and trace its existing
   routes, views, models, helpers, templates, and tests. Prefer code
   intelligence/LSP for symbol relationships when available; otherwise use
   workspace search (`rg`), file listing (`glob`), and focused file reads.
3. Make the smallest change that fully addresses the request. Follow existing
   Django patterns and preserve permission checks, ownership checks, CSRF
   protection, and private-media boundaries.
4. Edit source with the IDE patch/edit tool. Use the integrated terminal or
   PowerShell for Django commands, tests, and server startup. Do not claim a
   feature works based only on a successful server start.
5. Add or update focused tests for changed behavior. At minimum, run
   `python manage.py check` and the relevant test module; run
   `python manage.py test core` for broad workflow changes.
6. Report files changed, checks actually run and their outcomes, and any
   limitations. If a command fails, include the error and do not report it as
   passing.
7. Ask before making broad architectural changes, changing stored data, or
   adding external services/dependencies that are not necessary for the task.

## Data and security cautions

- Never send `.env`, secrets, credentials, or personal data to an AI or other
  external service.
- Do not share `db.sqlite3`, `private_media/`, uploaded CIN images, generated
  private documents, or logs containing sensitive information. Share only the
  minimum source files needed, after checking them for secrets and personal
  data.
- `.env` is local configuration. Use `.env.example` to understand required
  settings; generate a new local secret key rather than copying one.
- Keep uploads and generated documents private. Do not move them into static
  files or expose them through unprotected URLs.
- The local development server and SQLite setup are not a production
  deployment. Do not claim public availability, official government
  integration, or official certificate validity.
- OCR and registry matches are evidence for the prototype workflow, not proof
  of identity, official document authenticity, or eligibility outside the
  fictional dataset.
