import json
import logging
from datetime import UTC, datetime
from typing import Any

from concierge_agent.observability.pii_redactor import redact_payload


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line structured JSON for Cloud Logging."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "message": redact_payload(record.getMessage()),
        }
        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            log_entry["metadata"] = redact_payload(extra_fields)
        return json.dumps(log_entry)


def get_logger(name: str = "concierge_agent") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_intent(logger: logging.Logger, agent_name: str, tool_name: str, args: dict[str, Any]) -> None:
    logger.info(
        "agent_tool_intent",
        extra={"extra_fields": {"event": "intent", "agent": agent_name, "tool": tool_name, "args": args}},
    )


def log_outcome(
    logger: logging.Logger, agent_name: str, tool_name: str, status: str, latency_ms: float, result: Any
) -> None:
    logger.info(
        "agent_tool_outcome",
        extra={
            "extra_fields": {
                "event": "outcome",
                "agent": agent_name,
                "tool": tool_name,
                "status": status,
                "latency_ms": round(latency_ms, 2),
                "result": result,
            }
        },
    )
