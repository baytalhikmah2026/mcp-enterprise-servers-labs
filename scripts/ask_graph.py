"""An experiment: the local model answers questions about the supply chain in two ways.

  free:   it writes the database's language, Cypher, by itself
  tools:  it picks one of our two tools and a name

Run from the project folder:  uv run python scripts/ask_graph.py
"""
import anyio
from neo4j import RoutingControl
from neo4j.exceptions import Neo4jError

from larkspur.client.agent import connect, result_text, to_ollama_tools
from larkspur.client.catalog import Entry
from larkspur.llm import get_llm
from larkspur.servers.graph import build_server
from larkspur.settings import Settings
from larkspur.stores.graph import GraphStore

QUESTIONS = {  # question: the names that a right answer has to contain
    "Which suppliers are behind the pressure valve, directly or through its parts?": {
        "Corvane Valves", "Lindholt Springs", "Tessaly Polymers"},
    "Which products are hit if Tessaly Polymers drops out?": {"infusion pump", "QB-17"},
    "Which customers are hit if Lindholt Springs drops out?": {
        "Bellmere Clinics", "Norrvik Care Homes", "Rueda Hospital Group"},
    "Which suppliers are behind QB-17?": {"Brightwater Glass", "Tessaly Polymers"},
    "Which products need the steel spring, directly or through other parts?": {"infusion pump"},
}  # fmt: skip
SCHEMA = """You write one Cypher query for Neo4j and nothing else: no explanation, no code fences.
Nodes: (:Supplier {name}), (:Part {name}), (:Product {name}), (:Customer {name}).
Lines: (:Supplier)-[:MAKES]->(:Part), (:Part)-[:GOES_INTO]->(:Part), (:Part)-[:GOES_INTO]->(:Product),
(:Product)-[:DELIVERED_TO]->(:Customer). A part can go into a part that goes into a product."""


async def free(llm, settings: Settings, store: GraphStore, question: str) -> str:
    messages = [{"role": "system", "content": SCHEMA}, {"role": "user", "content": question}]
    answer = await llm.chat(model=settings.chat_model, messages=messages, options={"temperature": 0})
    query = answer.message.content.strip().strip("`").removeprefix("cypher").strip()
    print("      ", " ".join(query.split())[:150])
    try:
        plan = await store.driver.execute_query(f"EXPLAIN {query}", database_="neo4j")
        if plan.summary.query_type != "r":  # EXPLAIN looks at a query without running it
            return "refused: this query would write"
        found = await store.driver.execute_query(query, routing_=RoutingControl.READ, database_="neo4j")
    except Neo4jError as error:
        return f"error: {error.code}"
    return str([record.data() for record in found.records[:50]])


async def with_tools(llm, settings: Settings, client, question: str) -> str:
    tools = to_ollama_tools([Entry("graph", tool) for tool in (await client.list_tools()).tools])
    messages = [{"role": "user", "content": question}]
    answer = await llm.chat(model=settings.chat_model, messages=messages, tools=tools, options={"temperature": 0})
    if not answer.message.tool_calls:
        return "no tool"
    call = answer.message.tool_calls[0].function
    print("      ", call.name, dict(call.arguments))
    return result_text(await client.call_tool(call.name.removeprefix("graph__"), dict(call.arguments)))


async def main() -> None:
    settings = Settings(side="advisor")
    llm, store, right = get_llm(settings), GraphStore(settings), {"free": 0, "tools": 0}
    async with connect(build_server(settings)) as client:
        for question, names in QUESTIONS.items():
            print(question)
            for way, answer in (
                ("free", await free(llm, settings, store, question)),
                ("tools", await with_tools(llm, settings, client, question)),
            ):
                good = all(name in answer for name in names)
                right[way] += good
                print(f"  {way}: {'right' if good else 'WRONG'}" + ("" if good else f"  ({answer[:90]})"))
    await store.close()
    print(f"\nright answers: free {right['free']} of {len(QUESTIONS)}, tools {right['tools']} of {len(QUESTIONS)}")


anyio.run(main)
