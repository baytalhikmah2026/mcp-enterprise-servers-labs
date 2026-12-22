# Lab 42 stretch: a table that people can read

`scripts/who_may.py`:

```python
"""Print who may use which tool, as a table for people.

Run from the project folder:  uv run python scripts/who_may.py
"""
from larkspur.security.roles import Roles
from larkspur.settings import Settings

roles = Roles(Settings().policies_dir)
columns = sorted(roles.groups["everyone"])
print("| Tool | " + " | ".join(columns) + " |")
print("|---" * (len(columns) + 1) + "|")
for tool in sorted(roles.tools):
    marks = ["yes" if roles.may_use([role], tool) else "" for role in columns]
    print(f"| {tool} | " + " | ".join(marks) + " |")
```

It asks `may_use`, the same question that the gate asks. So the table can't tell a different story than the servers.
