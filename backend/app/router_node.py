import json
import re
from pathlib import Path
from typing import Dict, List, Literal, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.observability.tracer import observe
from app.retrieval.generator import _format_memory, get_qa_llm

RouteType = Literal["CONVERSATIONAL", "AGENT"]
VALID_ROUTES = {"CONVERSATIONAL", "AGENT"}

PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "v1" / "router_node.txt"


class RouterDecision(BaseModel):
    route: RouteType
    reason: str = ""


def _load_router_prompt() -> str:
    if not PROMPT_PATH.exists():
        raise FileNotFoundError(f"Router prompt not found: {PROMPT_PATH}")
    return PROMPT_PATH.read_text(encoding="utf-8").strip()


def _parse_route(raw: str) -> RouteType:
    cleaned = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)

    try:
        data = json.loads(cleaned)
        candidate = str(data.get("route") or data.get("result") or "").strip().upper()
        if candidate in VALID_ROUTES:
            return candidate  # type: ignore[return-value]
    except json.JSONDecodeError:
        pass

    upper = cleaned.upper()
    if "CONVERSATIONAL" in upper and "AGENT" not in upper:
        return "CONVERSATIONAL"

    # Safe default: route to AGENT so document grounding is never skipped
    return "AGENT"


@observe(name="router_node")
def router_node(
    query: str,
    summary: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
) -> RouteType:
    """Classify a user query into CONVERSATIONAL or AGENT."""
    system_prompt = _load_router_prompt()
    memory_str = _format_memory(summary=summary, history=history)
    user_content = (
        f"{memory_str}\n\nLatest query: {query}" if memory_str else f"Query: {query}"
    )

    llm = get_qa_llm()
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_content),
    ]

    try:
        structured_llm = llm.with_structured_output(RouterDecision)
        decision = structured_llm.invoke(messages)
        if decision and decision.route in VALID_ROUTES:
            return decision.route
    except Exception:
        pass

    response = llm.invoke(messages)
    return _parse_route(str(response.content))
