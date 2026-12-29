import logging
import os
import re
from typing import Any

from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import GoogleAuthError

_logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
_PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")
_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,16}\b")


def redact_pii_text(text: str) -> str:
    """Scrub PII via Google Cloud DLP when configured, with regex fallback."""
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    if project_id and os.getenv("ENABLE_CLOUD_DLP", "false").lower() == "true":
        try:
            from google.cloud import dlp_v2

            client = dlp_v2.DlpServiceClient()
            parent = f"projects/{project_id}"
            inspect_config = {
                "info_types": [
                    {"name": "EMAIL_ADDRESS"},
                    {"name": "PHONE_NUMBER"},
                    {"name": "CREDIT_CARD_NUMBER"},
                ]
            }
            deidentify_config = {
                "info_type_transformations": {
                    "transformations": [
                        {"primitive_transformation": {"replace_config": {"new_value": {"string_value": "[REDACTED]"}}}}
                    ]
                }
            }
            response = client.deidentify_content(
                request={
                    "parent": parent,
                    "inspect_config": inspect_config,
                    "deidentify_config": deidentify_config,
                    "item": {"value": text},
                }
            )
            return response.item.value
        except (GoogleAPICallError, GoogleAuthError, ImportError, OSError, RuntimeError, ValueError) as exc:
            _logger.debug("Cloud DLP de-identification skipped or failed: %s", exc)

    scrubbed = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    scrubbed = _PHONE_RE.sub("[REDACTED_PHONE]", scrubbed)
    scrubbed = _CARD_RE.sub("[REDACTED_CARD]", scrubbed)
    return scrubbed


def redact_payload(data: Any) -> Any:
    """Recursively redact PII from dicts, lists, and strings before logging/storage."""
    if isinstance(data, str):
        return redact_pii_text(data)
    if isinstance(data, list):
        return [redact_payload(item) for item in data]
    if isinstance(data, dict):
        return {k: redact_payload(v) for k, v in data.items()}
    return data
