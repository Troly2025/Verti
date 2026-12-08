# PDF Draft Lab v0.4

Client-side marked correction drafts. Unlike earlier versions, the app opens the original PDF with PDFDocument.load and leaves the original page contents and resources in place. Visible correction boxes and a draft label are appended; underlying original text and QR codes are not erased. The optional DRAFT-prefixed QR is placed on a separate page. This is not a substitute for an issuer document or signed original.

The source and replacement number are independent, and a change updates every exact matching numeric token in the derived editable text. The original number remains stable. Preview is generated from the actual output. Before enabling download, the app compares all original pages' dimensions and PDF.js rendered pixels outside marked regions, allowing at most 5/255 per color channel for rendering differences. If the check fails, download is blocked. Complex PDFs may fail validation; the changed cells may use equivalent fonts, and the original text remains extractable.

Run from this directory with python3 -m http.server 8000. Browser dependencies load from CDN. Test helpers with node --test core.test.mjs. The browser pipeline requires representative PDF integration testing.
