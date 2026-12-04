"""Check the studio, Muscriptor readiness, and current technique weights."""
import json
import sys
from urllib.request import urlopen


def ready():
    try:
        for url in ['http://127.0.0.1:4181/', 'http://127.0.0.1:8222/openapi.json']:
            with urlopen(url, timeout=1) as response:
                if response.status != 200:
                    return False
        with urlopen('http://127.0.0.1:8224/health', timeout=1) as response:
            return json.load(response).get('available') is True
    except Exception:
        return False


if __name__ == '__main__':
    sys.exit(0 if ready() else 1)
