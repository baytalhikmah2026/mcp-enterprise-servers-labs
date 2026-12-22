"""What the WAF noticed, one line per finding, newest last.

Run from the project folder:  uv run python scripts/waf_log.py [since, for example 5m]
"""
import json
import subprocess
import sys

since = sys.argv[1] if len(sys.argv) > 1 else "10m"
log = subprocess.run(["docker", "logs", "--since", since, "c5-waf"], capture_output=True, text=True, check=True)

for line in log.stdout.splitlines():
    if not line.startswith("{"):
        continue  # nginx's own lines
    entry = json.loads(line)["transaction"]
    for finding in entry["messages"]:
        details = finding["details"]
        print(f"{entry['response']['http_code']}  rule {details['ruleId']:<7}{finding['message']}")
        if details["data"]:
            print(f"     {details['data'][:150]}")
