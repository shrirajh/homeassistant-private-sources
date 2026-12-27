"""Application scoped objects, keyed so handlers in any module can reach them."""

from __future__ import annotations

from aiohttp import web

from .ahead import Ahead
from .ai import Reviews
from .certificates import Certificates
from .config import Settings
from .credentials import CredentialStore
from .db import Database
from .errors import Errors
from .gitops import Git
from .hacs import Hacs
from .hass import HomeAssistant
from .helper import Helper
from .hosts import Hosts
from .installer import Installer
from .repos import RepositoryStore
from .updater import Updater
from .usage import Usage
from .vault import Vault

SETTINGS: web.AppKey[Settings] = web.AppKey("settings", Settings)
DB: web.AppKey[Database] = web.AppKey("db", Database)
VAULT: web.AppKey[Vault] = web.AppKey("vault", Vault)
CREDENTIALS: web.AppKey[CredentialStore] = web.AppKey("credentials", CredentialStore)
GIT: web.AppKey[Git] = web.AppKey("git", Git)
HASS: web.AppKey[HomeAssistant] = web.AppKey("hass", HomeAssistant)
HOSTS: web.AppKey[Hosts] = web.AppKey("hosts", Hosts)
INSTALLER: web.AppKey[Installer] = web.AppKey("installer", Installer)
REPOS: web.AppKey[RepositoryStore] = web.AppKey("repos", RepositoryStore)
UPDATER: web.AppKey[Updater] = web.AppKey("updater", Updater)
HELPER: web.AppKey[Helper] = web.AppKey("helper", Helper)
CERTIFICATES: web.AppKey[Certificates] = web.AppKey("certificates", Certificates)
HACS: web.AppKey[Hacs] = web.AppKey("hacs", Hacs)
AI: web.AppKey[Reviews] = web.AppKey("ai", Reviews)
AHEAD: web.AppKey[Ahead] = web.AppKey("ahead", Ahead)
USAGE: web.AppKey[Usage] = web.AppKey("usage", Usage)
ERRORS: web.AppKey[Errors] = web.AppKey("errors", Errors)
