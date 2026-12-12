import os

# Set required env vars before importing app modules during pytest collection
os.environ.setdefault("JWT_SECRET", "pytest-secret-key-for-unit-tests-12345")
os.environ.setdefault("LLM_PROVIDER", "gemini")
os.environ.setdefault("LLM_API_KEY", "test-api-key")
os.environ.setdefault("LLM_MODEL", "gemini-2.5-flash")
