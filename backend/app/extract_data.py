from typing import List, Dict, Any, Union
import pymupdf

from app.extraction.text_extract import extract_page_text_blocks
from app.extraction.table_extract import extract_page_tables
from app.extraction.chart_extractor import (
    detect_page_chart_regions,
    crop_region_to_image_bytes,
    analyze_chart_with_vlm,
    _is_overlapping_any,
)
from app.extraction.image_extract import (
    extract_page_images,
    analyze_image_with_vlm,
)
from app.extraction.scan_ocr_extract import (
    is_scanned_page,
    ocr_page_with_vlm_fallback,
    ocr_image_bytes,
)

DOCUMENT_REGION_MIN_WORDS = 20


def _extract_visual_regions(
    page: pymupdf.Page,
    page_number: int,
    analyze_vlm: bool,
    ocr_confidence_threshold: float,
    prompt_version: str,
) -> List[Dict[str, Any]]:
    """
    Extracts charts and embedded images from a page (digital OR scanned).

    Each region is cropped and run through Tesseract first (cheap, local):
      - text-heavy regions (invoices, forms) -> "scanned_text" chunk
        (Tesseract text, or VLM transcription when OCR confidence is low)
      - chart / diagram regions -> VLM chart / image analysis (when analyze_vlm)
        regardless of Tesseract confidence, because bar values are not text.
    """
    items: List[Dict[str, Any]] = []

    regions: List[Dict[str, Any]] = []
    chart_bboxes = detect_page_chart_regions(page)
    for c_idx, bbox in enumerate(chart_bboxes):
        regions.append({"kind": "chart", "bbox": bbox, "index": c_idx})

    # Embedded images not already covered by a chart region (avoids duplicates)
    for img in extract_page_images(page, page_number):
        if _is_overlapping_any(img["bbox"], chart_bboxes):
            continue
        regions.append(
            {
                "kind": "image",
                "bbox": img["bbox"],
                "index": img["image_index"],
                "width": img["width"],
                "height": img["height"],
                "format": img["image_format"],
            }
        )

    for region in regions:
        bbox = region["bbox"]
        try:
            crop_bytes = crop_region_to_image_bytes(page, bbox, dpi=200)
        except Exception:
            continue

        # 1) Text-heavy region (scanned invoice / form): transcribe it.
        try:
            ocr = ocr_image_bytes(
                crop_bytes,
                confidence_threshold=ocr_confidence_threshold,
                use_vlm=analyze_vlm,
                prompt_version=prompt_version,
            )
        except Exception:
            ocr = {"text": "", "word_count": 0}

        if ocr["word_count"] >= DOCUMENT_REGION_MIN_WORDS and ocr["text"].strip():
            items.append(
                {
                    "page_number": page_number,
                    "type": "scanned_text",
                    "content": ocr["text"],
                    "bbox": bbox,
                    "metadata": {
                        "method": ocr.get("method", "tesseract"),
                        "confidence": ocr.get("confidence", 0.0),
                        "block_index": region["index"],
                        "source": f"embedded_{region['kind']}",
                    },
                }
            )
            continue

        # 2) Chart / diagram: always use the VLM when enabled.
        analysis = ""
        if analyze_vlm:
            try:
                if region["kind"] == "chart":
                    analysis = analyze_chart_with_vlm(
                        crop_bytes, prompt_version=prompt_version
                    )
                else:
                    analysis = analyze_image_with_vlm(
                        crop_bytes,
                        image_format="png",
                        prompt_version=prompt_version,
                    )
            except Exception as e:
                analysis = f"[VLM analysis error: {str(e)}]"

        if region["kind"] == "chart":
            items.append(
                {
                    "page_number": page_number,
                    "type": "chart",
                    "content": analysis if analysis else "[Financial Chart Region]",
                    "bbox": bbox,
                    "metadata": {
                        "chart_index": region["index"],
                        "has_vlm_analysis": bool(analysis),
                    },
                }
            )
        else:
            items.append(
                {
                    "page_number": page_number,
                    "type": "image",
                    "content": analysis if analysis else "[Visual Diagram/Image]",
                    "bbox": bbox,
                    "metadata": {
                        "image_index": region["index"],
                        "width": region["width"],
                        "height": region["height"],
                        "format": region["format"],
                    },
                }
            )

    return items


def extract_data(
    pdf_source: Union[str, bytes, bytearray],
    min_word_threshold: int = 50,
    ocr_confidence_threshold: float = 65.0,
    analyze_vlm: bool = False,
    prompt_version: str = "v1",
) -> List[Dict[str, Any]]:
    """
    Returns:
        List of all extracted elements across all pages:
        [
            {
                "page_number": int,
                "type": "text" | "table" | "chart" | "image" | "scanned_text",
                "content": str (text or markdown representation),
                "bbox": [x0, y0, x1, y1],
                "metadata": dict (e.g. cell info, table index, OCR confidence)
            },
            ...
        ]
    """
    if isinstance(pdf_source, (bytes, bytearray)):
        doc = pymupdf.open(stream=pdf_source, filetype="pdf")
    else:
        doc = pymupdf.open(pdf_source)

    all_extracted_items: List[Dict[str, Any]] = []

    try:
        for page_idx in range(len(doc)):
            page_number = page_idx + 1
            page = doc[page_idx]

            # -------------------------------------------------------------
            # Case 1: Scanned Page (word count < min_word_threshold)
            # Whole-page OCR, then ALSO extract charts/images on the page
            # (previously skipped, which lost chart values).
            # -------------------------------------------------------------
            if is_scanned_page(page, min_word_threshold=min_word_threshold):
                ocr_blocks = ocr_page_with_vlm_fallback(
                    page=page,
                    page_number=page_number,
                    confidence_threshold=ocr_confidence_threshold,
                    prompt_version=prompt_version,
                )
                for block in ocr_blocks:
                    all_extracted_items.append(
                        {
                            "page_number": page_number,
                            "type": "scanned_text",
                            "content": block["text"],
                            "bbox": block["bbox"],
                            "metadata": {
                                "method": block.get("method", "tesseract"),
                                "confidence": block.get("confidence", 0.0),
                                "block_index": block.get("block_index", 0),
                            },
                        }
                    )

                all_extracted_items.extend(
                    _extract_visual_regions(
                        page,
                        page_number,
                        analyze_vlm=analyze_vlm,
                        ocr_confidence_threshold=ocr_confidence_threshold,
                        prompt_version=prompt_version,
                    )
                )
                continue

            # -------------------------------------------------------------
            # Case 2: Digital Page (word count >= min_word_threshold)
            # -------------------------------------------------------------

            # Step 2a: Extract Financial Tables
            page_tables = extract_page_tables(page, page_number)
            for tbl in page_tables:
                all_extracted_items.append(
                    {
                        "page_number": page_number,
                        "type": "table",
                        "content": tbl["markdown"],
                        "bbox": tbl["bbox"],
                        "metadata": {
                            "table_index": tbl["table_index"],
                            "headers": tbl["headers"],
                            "cells": tbl["cells"],
                        },
                    }
                )

            # Step 2b: Charts + embedded images (scanned invoices/forms are OCR'd,
            # charts/diagrams go to the VLM)
            all_extracted_items.extend(
                _extract_visual_regions(
                    page,
                    page_number,
                    analyze_vlm=analyze_vlm,
                    ocr_confidence_threshold=ocr_confidence_threshold,
                    prompt_version=prompt_version,
                )
            )

            # Step 2c: Extract Narrative Text (preserve all readable text blocks)
            page_text_blocks = extract_page_text_blocks(
                page=page,
                page_number=page_number,
                ignore_rects=None,
            )
            for txt_block in page_text_blocks:
                all_extracted_items.append(
                    {
                        "page_number": page_number,
                        "type": "text",
                        "content": txt_block["text"],
                        "bbox": txt_block["bbox"],
                        "metadata": {
                            "block_index": txt_block["block_index"],
                        },
                    }
                )

    finally:
        doc.close()

    return all_extracted_items
