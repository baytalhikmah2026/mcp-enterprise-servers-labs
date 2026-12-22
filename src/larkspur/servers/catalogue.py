"""The data room's catalogue: addresses worked out when somebody asks, and suggestions while they type."""
from collections.abc import Callable

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.types import Completion, CompletionArgument, CompletionContext, PromptReference, ResourceTemplateReference

from larkspur.servers.prompts import COMPANIES, one_of

VERSIONS = ["1", "2"]  # the shapes a document can be read in; 1 stays the default, so old clients keep working
PARTS = ["company", "section", "doc"]  # the three parts of a document's address, in order


def suggest(documents: list[str], name: str, chosen: dict[str, str]) -> list[str]:
    """Every value the part called `name` can still have, given the parts chosen before it."""
    position = PARTS.index(name)
    values = set()
    for document in documents:
        parts = document.split("/")
        if all(chosen.get(PARTS[i], parts[i]) == parts[i] for i in range(position)):
            values.add(parts[position])
    return sorted(values)


def register_catalogue(mcp: MCPServer, documents: Callable[[], list[str]], read: Callable[[str], str]) -> None:
    """Add the address templates and the suggestions. `read` is the server's own checked reader."""

    @mcp.resource("dataroom://{company}/{section}/{doc}{?version}", name="document", title="One document",
                  mime_type="text/markdown")
    def document(company: str, section: str, doc: str, version: str = "1") -> str:
        """One data-room document. Version 1 is the plain text; version 2 starts with its source and length."""
        one_of("version", version, VERSIONS)
        name = f"{company}/{section}/{doc}"
        try:
            text = read(name)
        except ToolError as error:
            raise ResourceNotFoundError(str(error)) from None
        return text if version == "1" else f"> Source: {name} | {len(text.split())} words\n\n{text}"

    @mcp.resource("dataroom://{company}/{section}", name="section-index", title="Index of one section",
                  mime_type="text/markdown")
    def section_index(company: str, section: str) -> str:
        """The documents in one section, with their titles and lengths."""
        found = [d for d in documents() if d.startswith(f"{company}/{section}/")]
        if not found:
            raise ResourceNotFoundError(f"no section called {company}/{section}")
        lines = [f"# Index of {company}/{section}", "", "| Document | Title | Words |", "|---|---|---|"]
        for name in sorted(found):
            text = read(name)
            title = text.splitlines()[0].removeprefix("# ")
            lines.append(f"| {name} | {title} | {len(text.split())} |")
        return "\n".join(lines)

    @mcp.completion()
    async def complete(
        ref: PromptReference | ResourceTemplateReference,
        argument: CompletionArgument,
        context: CompletionContext | None,
    ) -> Completion | None:
        """Suggest values for a half-filled address or prompt, only from documents we already show."""
        chosen = (context.arguments if context else None) or {}
        if isinstance(ref, PromptReference):
            values = {"company": COMPANIES, "document": documents()}.get(argument.name, [])
        elif argument.name in PARTS:
            values = suggest(documents(), argument.name, chosen)
        else:
            values = []
        return Completion(values=[v for v in values if v.startswith(argument.value)])
