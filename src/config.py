"""Public service settings. Compose supplies the private client tokens."""
import os
from pathlib import Path

INFLUX_URL = os.getenv("INFLUX_URL", "http://127.0.0.1:8086").rstrip("/")
TOKEN_FILE = Path(os.getenv("TOKEN_FILE", "/write/token"))
KEY_DIR = Path(os.getenv("KEY_DIR", "/keys"))
ORG = "lecture"
BUCKET = "factory"
API = "http://127.0.0.1:8000/api/"
DASHBOARD = "http://127.0.0.1:3000"
