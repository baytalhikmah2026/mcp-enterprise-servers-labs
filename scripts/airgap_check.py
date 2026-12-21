"""Runs inside a container on the internal network: the internet must be out of reach,
and the data room's own services must still answer.

Started by:  docker compose -f infra/compose/compose.yaml --profile check run --rm airgap-check
"""
import sys
import urllib.request


def reachable(url: str) -> bool:
    try:
        urllib.request.urlopen(url, timeout=5)
        return True
    except OSError:
        return False


internet = reachable("https://pypi.org")
ollama = reachable("http://ollama:11434/api/tags")
print(f"internet (https://pypi.org): {'REACHABLE' if internet else 'blocked'}")
print(f"ollama   (http://ollama:11434): {'reachable' if ollama else 'NOT REACHABLE'}")
sys.exit(0 if not internet and ollama else 1)
