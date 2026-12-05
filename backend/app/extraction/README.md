# Extraction

Turns a PDF page into typed items (`text`, `table`, `chart`, `image`, `scanned_text`), each with `page_number`, `bbox`, `content`, `metadata`.

```mermaid
flowchart TD
    P[PDF page] --> S{Under 50 words?}
    S -- Yes: scanned --> O[Whole-page OCR<br/>Tesseract]
    O --> OC{Avg confidence at least 65?}
    OC -- Yes --> OT[Tesseract blocks]
    OC -- No --> OV[Gemini VLM transcription]
    S -- No: digital --> TB[Tables<br/>PyMuPDF find_tables]
    OT --> V
    OV --> V
    TB --> V[Visual regions<br/>charts + embedded images]
    V --> W{OCR crop has 20+ words?}
    W -- Yes: invoice or form --> DOC[scanned_text chunk<br/>Tesseract, or VLM if confidence under 65]
    W -- No: chart or diagram --> VLM[Gemini chart / image analysis]
    V --> TX[Narrative text blocks]
    DOC --> OUT[Typed items with bboxes]
    VLM --> OUT
    TX --> OUT
```

Scanned pages now also run the visual-region step. Before, charts on scanned pages were skipped and their values were lost.
