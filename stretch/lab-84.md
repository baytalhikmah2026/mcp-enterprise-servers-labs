# Lab 84, Stretch Challenge: and what happened after that?

In `scripts/night_watch.py`, `import re` joins the imports. Below the line with `facts = …`, before anything is printed:

```python
            for account in sorted(set(re.findall(r"account=(\S+)", result_text(came_in)))):
                taken = await soc.call_tool(
                    "search_logs",
                    {"company": company, "day": day, "system": "files", "words": f"account={account} action=download"},
                )
                facts += f"\nWhat {account} downloaded that day:\n{result_text(taken)}"
```

**Which word separates the two?** `download`. The real plant-admin opens files all day long, but downloads nothing. That's luck, and it's how our invented day was made. In a real log, you'd compare the *time* as well: only lines after the login that worked.

**Why do we look up the account in code, and not let the AI do it?** Because the name comes out of a line that a stranger could have written. As a word to search for, it can do no harm. As a sentence for a model that has tools, it could.
