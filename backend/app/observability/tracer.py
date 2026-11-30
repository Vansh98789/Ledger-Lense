from pathlib import Path
import os
from functools import wraps
from typing import Any, Callable
from dotenv import load_dotenv

# Ensure backend/.env is loaded before checking env vars
_env_path = Path(__file__).resolve().parents[2] / ".env"
if _env_path.exists():
    load_dotenv(_env_path)

# Check if Langfuse credentials are configured
LANGFUSE_ENABLED = bool(
    os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")
)

if LANGFUSE_ENABLED:
    try:
        from langfuse import Langfuse, get_client, observe

        # Global client for manual flushing
        langfuse_client = Langfuse()

        def flush_traces():
            # Ensure all queued events are uploaded before process exit.
            langfuse_client.flush()

        class LangfuseContextWrapper:
            def update_current_trace(
                self,
                name: str = None,
                user_id: str = None,
                tags: list = None,
                metadata: dict = None,
                session_id: str = None,
                **kwargs: Any,
            ):
                try:
                    meta = dict(metadata or {})
                    if user_id:
                        meta["user_id"] = user_id
                    if tags:
                        meta["tags"] = tags
                    if session_id:
                        meta["session_id"] = session_id
                    get_client().update_current_span(name=name, metadata=meta)
                except Exception:
                    pass

            def score_current_trace(self, *args, **kwargs):
                try:
                    get_client().score_current_trace(*args, **kwargs)
                except Exception:
                    pass

        langfuse_context = LangfuseContextWrapper()

    except Exception:
        LANGFUSE_ENABLED = False

if not LANGFUSE_ENABLED:
    # Safe Dummy Implementations (No-Op when Langfuse is disabled)
    def observe(*dargs, **dkwargs):
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                return func(*args, **kwargs)

            return wrapper

        return decorator

    class DummyContext:
        def update_current_trace(self, *args, **kwargs):
            pass

        def score_current_trace(self, *args, **kwargs):
            pass

    langfuse_context = DummyContext()

    def flush_traces():
        pass

