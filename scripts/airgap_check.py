"""Runs inside a container on the internal network: the internet must be out of reach.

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
print(f"internet (https://pypi.org): {'REACHABLE' if internet else 'blocked'}")
sys.exit(1 if internet else 0)
