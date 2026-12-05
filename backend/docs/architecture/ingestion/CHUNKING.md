# Chunking

Entry point: `chunk_document_items()` in `app/chunking/__init__.py`. Five chunkers each pick their own `type`, then output is sorted by `(page_number, y0)`.

| Type | Rule | Overlap | bbox |
|---|---|---|---|
| `text` | Group blocks by page up to 300 words | 1 block | Union of blocks |
| `table` | 12 rows or fewer: one chunk. Larger: 12-row windows with header repeated | 1 row | Interpolated by row |
| `chart` | One chart, one chunk | None | Chart box |
| `image` | One image, one chunk, decorative images dropped | None | Image box |
| `scanned_text` | Like text. If average OCR confidence is under 65, re-crop and re-read with the VLM | 1 block | Union of blocks |

`scanned_text` records `method`: `tesseract`, `vlm_fallback` or `vlm_targeted_rescan`.

| Parameter | Default |
|---|---|
| `max_text_words` | 300 |
| `max_table_rows` | 12 |
| `text_overlap_blocks` | 1 |
| `table_overlap_rows` | 1 |
| `ocr_confidence_threshold` | 65.0 |

Chunk: `{ chunk_type, page_number, bbox, content, metadata }`.
