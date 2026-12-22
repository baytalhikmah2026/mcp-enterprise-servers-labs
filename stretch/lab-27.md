# Lab 27 stretch: ask a person

In `src/larkspur/client/agent.py`, a small question at the keyboard, above `run_agent`:

```python
async def a_person_agrees(name: str, arguments: dict) -> bool:
    """Show the person the whole action, and wait for a yes."""
    print(f"\n  The agent wants to call {name}:")
    for key, value in arguments.items():
        print(f"    {key}: {value!r}")
    reply = await anyio.to_thread.run_sync(input, "  Allow this? [y/N] ")
    return reply.strip().lower() == "y"
```

`run_agent` gets one more argument, `ask_person: bool = False`. Then a new branch right after the one with the
second look:

```python
                elif name not in only_read and ask_person and not await a_person_agrees(name, arguments):
                    text = f"{name} was stopped by the user. Answer the question without it."
                    refused.add(asked)
```

In `main`, add the flag and pass it on:

```python
    parser.add_argument("--ask", action="store_true", help="ask before the agent changes anything")
```

```python
    ask = partial(run_agent, ask_person=args.ask)
    answer = anyio.run(ask, args.question, settings, load_server(args.server), args.prompt, prompt_arguments)
```

(`from functools import partial` at the top.)

Two details matter here. `!r` shows the text with its line breaks and odd characters visible, so nothing can hide
in it. And the answer without a key press is *no*: just pressing Enter stops the action.

People get tired of questions, too. Ask only about actions that change something, or everybody will soon press
"y" without reading.
