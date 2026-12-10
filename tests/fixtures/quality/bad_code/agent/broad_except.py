import logging

logger = logging.getLogger(__name__)


def call_model(prompt: str) -> str:
    try:
        return prompt.upper()
    except Exception:
        logger.warning("model call failed")
        return ""
