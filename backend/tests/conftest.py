import os

os.environ.setdefault("JWT_SECRET", "test-secret-with-at-least-32-characters!!")
os.environ["DATABASE_URL"] = "sqlite://"
os.environ.pop("ENVIRONMENT", None)
