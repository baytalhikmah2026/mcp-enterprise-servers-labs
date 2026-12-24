"""Where each of our servers lives on the network: its port, its address, its certificate, its scope."""
from urllib.parse import urlsplit

from larkspur.settings import Settings

PORTS = {
    "dataroom": 8101, "finance": 8102, "ip-library": 8103, "blobs": 8104, "plant-stream": 8106, "gateway": 8107,
    "memory": 8108, "numbers-desk": 8109, "sealed-desk": 8111, "market-wire": 8113,
    "inventory": 8115, "plant-control": 8116,
}


def for_server(settings: Settings, name: str) -> Settings:
    """The same settings, seen from one server: every server has its own port, address and certificate."""
    if name == "dataroom":
        return settings  # its values are the defaults, since Lab 21
    port = PORTS[name]
    changes = {
        "http_port": port,
        "public_url": f"https://localhost:{port}/mcp",
        "allowed_hosts": f"localhost:{port},127.0.0.1:{port},{name}:{port}",  # the last one: inside the containers
        "server_cert": name,
    }
    # These three call other servers, too: with their own certificate, and under their own name
    secrets = {
        "gateway": settings.gateway_secret, "numbers-desk": settings.numbers_desk_secret,
        "sealed-desk": settings.sealed_desk_secret,
    }
    if name in secrets:
        changes |= {"client_cert": name, "server_client_id": f"larkspur-{name}", "server_secret": secrets[name]}
    return settings.model_copy(update=changes)


def scopes_for(settings: Settings, address: str) -> list[str]:
    """The rights to ask for when we call the server at this address."""
    names = {port: name for name, port in PORTS.items()}
    name = names.get(urlsplit(address).port, "dataroom")
    if name == "dataroom":
        return settings.agent_scopes.split()
    writes = ("memory", "inventory", "plant-control")
    return [f"{name}:read", f"{name}:write"] if name in writes else [f"{name}:read"]
