"""Where each of our servers lives on the network: its port, its address, its certificate, its scope."""
from urllib.parse import urlsplit

from larkspur.settings import Settings

PORTS = {"dataroom": 8101, "finance": 8102, "ip-library": 8103, "blobs": 8104, "plant-stream": 8106}


def for_server(settings: Settings, name: str) -> Settings:
    """The same settings, seen from one server: every server has its own port, address and certificate."""
    if name == "dataroom":
        return settings  # its values are the defaults, since Lab 21
    port = PORTS[name]
    return settings.model_copy(
        update={
            "http_port": port,
            "public_url": f"https://localhost:{port}/mcp",
            "allowed_hosts": f"localhost:{port},127.0.0.1:{port}",
            "server_cert": name,
        }
    )


def scopes_for(settings: Settings, address: str) -> list[str]:
    """The rights to ask for when we call the server at this address."""
    names = {port: name for name, port in PORTS.items()}
    name = names.get(urlsplit(address).port, "dataroom")
    return settings.agent_scopes.split() if name == "dataroom" else [f"{name}:read"]
