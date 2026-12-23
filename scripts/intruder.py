"""An intruder inside the cluster pretends to be the guard, and calls the data room behind its back.

Runs in a pod:  kubectl -n larkspur exec -i deploy/dataroom-jobs -c dataroom -- python - <scripts/intruder.py
"""
import urllib.error
import urllib.request

FORGED = {"X-SSL-Client-Verify": "SUCCESS", "X-SSL-Client-DN": "CN=agent", "Content-Type": "application/json"}

for name in ("dataroom", "dataroom-blue"):  # through the switchboard, and around it
    letter = urllib.request.Request(f"http://{name}.larkspur:8101/mcp", data=b"{}", headers=FORGED)
    try:
        answer = f"it answers ({urllib.request.urlopen(letter, timeout=5).status})"
    except urllib.error.HTTPError as error:
        answer = f"it answers ({error.code})" if error.code != 403 else "refused by the switchboard (403)"
    except OSError as error:
        answer = f"hung up on us ({type(error).__name__})"
    print(f"{name:<14} {answer}")
