# A1 Signing Automation

A local-first web application for Hong Kong IPO A1 signing-page workflows.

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
* SQLite project persistence
* Jingtian & Gongcheng logo with the default red-and-white website theme

## Run locally

```bash
python -m pip install -r requirements.txt
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

## GitHub Pages preview

The `docs/` directory is a static, non-confidential interface preview for GitHub Pages. GitHub Pages cannot run the FastAPI backend, so project persistence, rules preview and Word/ZIP generation are disabled there. Run the application locally for the complete workflow.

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
* `storage.py`: SQLite persistence
* `static/`: browser UI
* `tests/test_rules.py`: rule regression tests

## Privacy before sharing

The local SQLite database is intentionally excluded from Git because saved projects may contain client, company and signatory information. The repository includes only the fictional `examples/project_example.json`; matter-specific examples should remain local.

## Recommended next iteration

The next version can add a Rules Library editor, template uploads, template versioning, manual per-person overrides, Excel import, audit logs, and more IPO stages such as hearing and listing.
