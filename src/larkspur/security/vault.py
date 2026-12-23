"""Short-lived database logins from the vault. Nobody types them, and nobody writes them down."""
import logging
import time

import anyio
import hvac

from larkspur.settings import Settings

log = logging.getLogger(__name__)


class DatabaseLogins:
    """Fetches a login for the finance database, and uses it for a while before it asks for the next one."""

    KEEP = 300  # seconds. The vault ends each login after 15 minutes, so we move on long before that

    def __init__(self, settings: Settings, role: str = "finance-reader") -> None:
        self.settings, self.role = settings, role
        self.login: tuple[str, str] | None = None
        self.good_until = 0.0
        self.lock = anyio.Lock()

    async def current(self) -> tuple[str, str]:
        """A user name and a password that work right now."""
        async with self.lock:  # one at a time: two connections that open together share one login
            if self.login is None or time.monotonic() > self.good_until:
                # hvac waits for the network, so it does that in a thread, and other callers aren't held up
                self.login = await anyio.to_thread.run_sync(self.fetch)
                self.good_until = time.monotonic() + self.KEEP
            return self.login

    def forget(self) -> None:
        """This login has stopped working. Ask for a new one next time."""
        self.login = None

    def fetch(self) -> tuple[str, str]:
        vault = hvac.Client(url=self.settings.vault_address, timeout=5)
        if self.settings.vault_token_file:  # in the cluster: "here's my pass, ask Kubernetes whether it's real"
            vault.auth.kubernetes.login(role="finance", jwt=self.settings.vault_token_file.read_text())
        else:
            vault.auth.approle.login(
                role_id=self.settings.vault_role_id, secret_id=self.settings.vault_secret_id.get_secret_value()
            )
        lease = vault.secrets.database.generate_credentials(name=self.role)
        log.info("a new database login: %s, good for %d minutes", lease["data"]["username"], lease["lease_duration"] // 60)
        return lease["data"]["username"], lease["data"]["password"]
