import requests


def fetch_remote_status() -> object:
    return requests.get("https://example.com/api/status", timeout=2)
