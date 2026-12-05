"""
Shared Gemini vision client for all VLM calls (chart, image, OCR fallback).

Env vars:
    GEMINI_API_KEY (or GOOGLE_API_KEY)  required
    GEMINI_VLM_MODEL                    optional; falls back to GEMINI_JUDGE_MODEL,
                                        then to DEFAULT_VLM_MODEL
"""

import base64
import os
from typing import Any, Optional

from langchain_core.messages import HumanMessage

DEFAULT_VLM_MODEL = "gemini-3.5-flash-lite"

_vlm = None


def _get_vlm():
    global _vlm
    if _vlm is not None:
        return _vlm

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY (or GOOGLE_API_KEY) is not set for VLM calls.")

    from langchain_google_genai import ChatGoogleGenerativeAI

    model_name = (
        os.getenv("GEMINI_VLM_MODEL")
        or os.getenv("GEMINI_JUDGE_MODEL")
        or DEFAULT_VLM_MODEL
    )
    _vlm = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        temperature=0.1,
    )
    return _vlm


def _content_to_text(content: Any) -> str:
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
            elif hasattr(item, "text"):
                parts.append(item.text)
        return "\n".join(parts).strip()
    return str(content).strip()


def call_vision(prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> str:
    """Send a prompt plus one image to Gemini and return the text reply."""
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
        ]
    )
    response = _get_vlm().invoke([message])
    return _content_to_text(response.content if hasattr(response, "content") else response)
