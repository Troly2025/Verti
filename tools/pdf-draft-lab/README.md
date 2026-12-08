# PDF Draft Lab

A small client-side draft editor for documents you own or are authorised to edit. The original PDF remains unchanged. This is not a tool for modifying issuer documents, payment references, signatures or authentication codes.

## Run locally

From this directory, run:

    python3 -m http.server 8000

Open http://localhost:8000 in a modern browser. Internet access is required to fetch the pinned PDF.js, pdf-lib, fontkit and QR libraries and the Noto Sans font. The PDF content is processed by the application in browser memory; it is not uploaded by the application. The external dependencies should be self-hosted and reviewed before sensitive production use.

## Workflow

1. Choose a text-based PDF (max 25 MB and 100 pages).
2. Inspect the original page preview and the candidate number at the second-largest distinct font size. If it is absent or ambiguous, select another candidate or type the numeric value.
3. Set the QR payload template with {n}. This is literal substitution, not executable code. The resulting payload always starts with DRAFT|.
4. Edit extracted text blocks, apply the selected number when desired, and download a new searchable PDF draft.

Output reconstructs text in reading order, uses Noto Sans, has visible EDITED DRAFT - NOT ORIGINAL labels on every page, and includes a newly generated internal-reference QR on a separate page. Original appearance, logos, graphics, existing QR, signatures and embedded attachments are not copied. Scans require external OCR. The second-largest font is a heuristic, not a guarantee.

## Tests

    node --test core.test.mjs

Tests cover font-size selection, leading zeros, manual-safe template substitution, editing, and line wrapping. Browser integration needs separate testing on representative self-authored PDFs.

## Hosting

This is a static app. Deploy the directory as a separate static site if desired; no changes to the existing Verti site are needed. The source branch does not automatically deploy. Do not merge into production merely to preview.
