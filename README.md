# IPO Signing Page Automation

A browser-first web application for Hong Kong IPO A1 and long-board signing-page workflows. The GitHub Pages version generates its Word files and ZIP packs inside the user's browser, without sending matter data to an application server.

## Current MVP

The app supports:

* Project setup, issuer counsel and sponsor counsel configuration
* Issuer and controlling-shareholder entity records
* Signatories with multiple capacities
* Selectable salutation values with support for a custom salutation
* Searchable bilingual title presets, ordered multi-title selection, and reusable project-specific titles
* Director-over-senior-management output priority without deleting the underlying capacity data
* Rule-driven A1 signing checklist generation
* Checklist-wide references such as A6, A14, and P13 shared by the preview and ZIP pack
* Word signing-page generation
* ZIP packaging in reference-style signatory folders with person/entity-aware filenames
* Side-based output for issuer counsel, sponsor counsel, or all documents
* M103 as checklist-only because it is generated electronically at submission
* Former Director rule fixed to include both Former Director DDQ and background/litigation confirmation
* Pure Senior Management training disabled by default, with an optional project-level toggle
* DSM attendance copies named and placed under each applicable checklist signatory, matching the supplied precedent pack
* Complete issuer-side titles merged across a person's capacities, with entity-specific representative titles kept separate
* Purpose footers on every generated signing-page document
* Signing-page purpose appears only in the footer, without a duplicate body label
* Signatory names and issuer/controlling-shareholder names are bold wherever they appear in signing-page bodies
* Jingtian & Gongcheng logo with the default red-and-white website theme
* No project persistence in the GitHub Pages version: refreshing or closing the page clears the current input

### Long Board workflow

The separate `/long-board` workspace supports:

* A separate long-board workspace, without mixing its inputs with the A1 workflow
* One consolidated long-board catalogue informed by both Y-Power and Skyline; the projects are evidence sources rather than user-selectable presets
* Corporate and individual signatories with multiple roles, including director, CEO, CFO, senior management, company secretary and controlling shareholder
* An editable document catalogue with Checklist number, section, bilingual name, applicable scope, copies, responsible party, Word-generation toggle, template family, purpose and notes
* Explicit responsible-party labels for issuer counsel, sponsor counsel, auditor, overseas counsel, share registrar, receiving bank, company and other parties
* Expanded preview by actual company/person, with multi-role deduplication inside each document rule
* A4 landscape Word Checklist with repeating headers and non-splitting rows
* A4 Word signing pages with explicit page breaks, bold names/titles and a purpose footer on every page
* One complete long-board ZIP entry point covering every enabled signing page with an available template, regardless of responsible intermediary
* ZIP filenames based on the Checklist number and the applicable person/company name
* Checklist-only entries for documents owned by another intermediary or not yet supported by a signing-page template
* No `Generation Manifest.txt` in the long-board signing pack

## GitHub Pages version

The published app is served from `docs/` and includes both `docs/index.html` (A1) and `docs/longboard.html` (long board). Rules preview, DOCX generation and ZIP packaging all run locally in the browser. The required browser libraries are included in `docs/vendor/`, so the generator does not depend on a separate CDN at runtime.

The Pages version deliberately does not save projects and does not include Word-to-PDF conversion. This keeps matter data out of a project database and avoids the need for a paid cloud application server. Users should download the generated Word or ZIP files before refreshing or closing the page.

## Optional local server version

The original FastAPI version remains available for local use when project persistence or local LibreOffice PDF conversion is needed:

```bash
python -m pip install -r requirements.txt
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. Use the workflow switch in the top-right corner, or open `http://127.0.0.1:8000/long-board` directly.

### Word to PDF

The conversion card accepts either one `.docx` or a `.zip` containing multiple Word files. Conversion is performed locally and the uploaded files are removed with the temporary working directory after the download is prepared.

The converter uses LibreOffice in headless mode. If the website reports that the conversion service is unavailable, install LibreOffice or point the app to its `soffice` executable before starting the server:

```bash
SOFFICE_PATH="/Applications/LibreOffice.app/Contents/MacOS/soffice" uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

The input limit is 200 MB and a ZIP may contain up to 300 Word files. Non-Word files in the ZIP are ignored. The converter is intended for signing packs generated by this website, which use explicit page breaks. Review the converted PDF when processing older Word files that rely on blank paragraphs for pagination, because LibreOffice may reflow that legacy layout.

## Data model

The logic is organised as:

`Project -> Person -> Position(s) + Capacity -> Represented Entity -> Document Rule -> Template Family -> Copies / Scope -> Responsible Side`

Positions compose the bilingual title shown in the generated documents. Capacities remain separate and continue to control which documents are generated. This allows one person to have multiple capacities, such as an executive director who also signs for the issuer, or a senior manager who is also a joint company secretary.

## Important rule assumptions in this MVP

* Issuer Counsel and Sponsor Counsel default documents follow the responsibilities mapped from the supplied precedent pack.
* These mappings are isolated in `rules.py`, so they can be changed without rewriting the Word generators.
* M103 is checklist-only.
* Working Capital Confirmation and CSRC Indemnity use the corporate general signing-page family.
* Controlling Shareholder B2B and litigation confirmations use the bilingual corporate ZLHK-style family.
* Corporate Connected Persons Questionnaire and Competing Business Questionnaire use the Chinese representative format from the supplied examples.
* Senior Management training confirmation is optional and uses wording for a senior manager, without stating that the person is an executive director.
* Where a person is both a director and senior management, only the director group is output; its DDQ uses the combined director-and-senior-management name.
* Checklist numbering continues across capacities and represented entities. Side-filtered packs keep the full Checklist references instead of renumbering.
* Checklist headers show the person's complete English title and, when supplied, Chinese title.
* Signing-page footer labels come from the document rule, so every page states its intended use.

## Main files

* `app.py`: FastAPI application and download endpoints
* `rules.py`: role-to-document rules
* `schemas.py`: project data model
* `docgen.py`: DOCX and ZIP generation
* `longboard_schemas.py`: long-board project, subject and document data model
* `longboard_rules.py`: consolidated source-informed catalogue, responsibility mapping, applicability rules and preview expansion
* `longboard_docgen.py`: long-board Checklist, Word signing-page and ZIP generation
* `storage.py`: SQLite persistence
* `static/`: browser UI
* `docs/`: self-contained GitHub Pages app
* `docs/browser-docgen.js`: in-browser A1 and long-board rules, Word generation and ZIP packaging
* `tests/test_rules.py`: rule regression tests
* `tests/test_longboard.py`: long-board catalogue, responsibility mapping, deduplication, naming and Word-generation tests
* `tests/browser_generation_smoke.cjs`: smoke test for the Pages-side DOCX and ZIP generators

## Privacy before sharing

The local SQLite database is intentionally excluded from Git because saved projects may contain client, company and signatory information. The repository includes only the fictional `examples/project_example.json`; matter-specific examples should remain local.

## Recommended next iteration

The next version can add a Rules Library editor, template uploads, template versioning, manual per-person overrides, Excel import, audit logs, and more IPO stages such as hearing and listing.
