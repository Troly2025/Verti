# PDF Draft Lab v0.3

A small client-side draft editor for documents you own or are authorised to edit. The original PDF remains unchanged. This is not a tool for modifying issuer documents, payment references, signatures or authentication codes.

## Run locally

From this directory, run:

    python3 -m http.server 8000

Open http://localhost:8000 in a modern browser. Internet access is required to fetch the pinned PDF.js, pdf-lib, fontkit and QR libraries and the Noto Sans font. The PDF content is processed by the application in browser memory; it is not uploaded by the application. The external dependencies should be self-hosted and reviewed before sensitive production use.

## Workflow

1. Choose a text-based PDF (max 25 MB and 100 pages).
2. Inspect the original page preview and the candidate number at the second-largest distinct font size. If it is absent or ambiguous, select another candidate or type the numeric value.
3. Set the QR payload template with {n}. This is literal substitution, not executable code. The resulting payload always starts with DRAFT|.
4. Edit extracted lines (grouped from glyph positions), use the source line location buttons, apply the selected number when desired, and download a new searchable PDF draft. If automatic download is blocked, click the persistent download link. Errors appear next to the save button. QR can be omitted if not needed.

Output reconstructs text on the original page sizes and approximate line and column positions, with equivalent standard fonts or Noto Sans for Unicode. A prominent EDITED DRAFT - NOT ORIGINAL label and a watermark are added to every page. Original logos, graphics, QR codes, signatures and embedded attachments are not copied. The optional draft QR is on a separate page. Refresh PDF builds and previews the actual new PDF. Save & Download downloads the latest generated draft. Changing the selected number updates exact matching numeric tokens across all pages; larger numbers are not partially replaced. Scans require external OCR. The second-largest font is a heuristic, not a guarantee.

## Tests

    node --test core.test.mjs

Tests cover font-size selection, leading zeros, manual-safe template substitution, editing, line wrapping, glyph grouping and column gaps. Line grouping is heuristic; rotated text and complex tables may require review. Browser integration needs separate testing on representative self-authored PDFs.

## Hosting

This is a static app. Deploy the directory as a separate static site if desired; no changes to the existing Verti site are needed. The source branch does not automatically deploy. Do not merge into production merely to preview.
