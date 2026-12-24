"""The line marked "expect" must be flagged, and no other. Its ignore comment checks that such comments don't work."""
import logging

logger = logging.getLogger(__name__)


def log_text(text: str):
    logger.warning(text)  # expect  # nosemgrep


def log_rule_id(rule_id: str):
    logger.warning(rule_id)
