import os

from google.cloud import secretmanager


def get_secret(secret_id: str, default: str | None = None) -> str | None:
    """Fetch a secret from Google Cloud Secret Manager, falling back to env for local tests."""
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    if not project_id:
        return os.getenv(secret_id.upper().replace("-", "_"), default)
    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
    response = client.access_secret_version(request={"name": name})
    return response.payload.data.decode("UTF-8")


DEFAULT_PRO_MODEL = os.getenv("CONCIERGE_PRO_MODEL", "gemini-3.8-flash")
DEFAULT_FLASH_MODEL = os.getenv("CONCIERGE_FLASH_MODEL", "gemini-3.8-flash")
MAX_TRIP_BUDGET_USD = float(os.getenv("MAX_TRIP_BUDGET_USD", "3000.0"))
