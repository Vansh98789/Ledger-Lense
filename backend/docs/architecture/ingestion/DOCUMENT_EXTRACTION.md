# Document Extraction

Full flow, decision rules and limits: [extraction README](../../../app/extraction/README.md).

| Content | Tool | Why |
|---|---|---|
| Text | PyMuPDF | Native coordinates and reading order |
| Tables | PyMuPDF `find_tables()` | No Ghostscript, handles borderless tables |
| Charts and diagrams | Gemini VLM | Only way to read values drawn as bars |
| Scanned pages, invoices, forms | Tesseract, Gemini VLM below 65 confidence | Fast and local first |

Each item:

```json
{ "type": "text | table | chart | image | scanned_text",
  "page_number": 1, "bbox": [x0, y0, x1, y1],
  "content": "...", "metadata": {} }
```

Table filter (`is_valid_financial_table`): rejects any cell over 35 words and tables under 15% numeric cells, so prose is not stored as a table.
Text extraction reads the left column, then the right, and treats blocks wider than 65% of the page as headers.
