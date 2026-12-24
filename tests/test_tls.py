"""Mutual TLS, on a real port: who gets a conversation with the data room, and who doesn't."""
import ssl
import subprocess
import threading
import time

import httpx2
import pytest
import uvicorn

from larkspur.security.tls import client_context, server_context
from larkspur.servers.http import create_app


@pytest.fixture(scope="module")
def certificates(tmp_path_factory):
    """Two CAs: ours, and one a rival made with the same script and the same names."""
    folder = tmp_path_factory.mktemp("certs")
    for ca in ("ours", "rival"):
        subprocess.run(["scripts/make_dev_ca.sh", str(folder / ca)], check=True)
    return folder


@pytest.fixture
def address(settings, certificates):
    """The data room, running with our certificates on a free port."""
    settings.certs_dir = certificates / "ours"
    settings.revocation_list = ""  # the practice CA has none
    settings.allowed_hosts = "localhost:*"
    tls = server_context(settings)
    config = uvicorn.Config(
        create_app(settings), port=0, log_config=None, ssl_context_factory=lambda config, default: tls
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"https://localhost:{server.servers[0].sockets[0].getsockname()[1]}/mcp"
    server.should_exit = True
    thread.join()


def test_with_our_certificate_we_get_in(address, settings):
    # The door opens. That a token is missing is the next question, and an answer from the data room.
    assert httpx2.post(address, verify=client_context(settings)).status_code == 401


def test_without_a_certificate_nobody_gets_in(address, certificates):
    trusts_us = ssl.create_default_context(cafile=certificates / "ours" / "ca.crt")
    with pytest.raises(httpx2.TransportError):
        httpx2.get(address, verify=trusts_us)


def test_the_right_name_from_the_wrong_ca_does_not_count(address, certificates):
    rival = ssl.create_default_context(cafile=certificates / "ours" / "ca.crt")
    rival.load_cert_chain(certificates / "rival" / "agent.crt", certificates / "rival" / "agent.key")
    with pytest.raises(httpx2.TransportError):
        httpx2.get(address, verify=rival)


def test_the_agent_checks_the_data_room_too(address, settings, certificates):
    settings.certs_dir = certificates / "rival"  # an agent that trusts another CA
    with pytest.raises(httpx2.ConnectError, match="certificate verify failed"):
        httpx2.get(address, verify=client_context(settings))


def test_the_health_page_says_two_letters_and_nothing_else(address, settings):
    answer = httpx2.get(address.replace("/mcp", "/health"), verify=client_context(settings))
    assert (answer.status_code, answer.text) == (200, "ok")
