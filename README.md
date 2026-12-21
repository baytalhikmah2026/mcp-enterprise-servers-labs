# Larkspur data room

Orrinmoor Advisory's AI data room for Project Larkspur, the possible merger of
Quillon Biotherapeutics and Halvenwick Devices.

AI analysts reach the deal data only through MCP servers that we build, secure and run.

## How the pieces fit

      MCP host (AI app)            MCP server                Data
     +-------------------+       +------------------+      +---------------------+
     |  analyst agent    |       |  larkspur-*      |      |  deal documents,    |
     |   + MCP client  --+-------+-> tools          +------+> databases, files   |
     |   + local model   |  MCP  |   resources      |      |  (synthetic only)   |
     +-------------------+       |   prompts        |      +---------------------+
                                 +------------------+

- **Host:** the AI application the analyst uses. It holds the model and one MCP client per server.
- **Client:** the part of the host that speaks MCP to exactly one server.
- **Server:** our code. It offers tools (actions), resources (things to read) and prompts (ready-made questions).

## Folders

| Folder | What lives there |
|---|---|
| `deal-log/` | One memo per deal phase: what the data room offers and the evidence |

## Rules

- Only synthetic data. No real company, person or customer data.
- Secrets never go into Git (see `.gitignore`).
