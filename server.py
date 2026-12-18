"""Loopback pilot for the 4IMPORT GPSR demo. Requires Python 3.11+."""
import argparse
import csv
import hashlib
import json
import os
import re
import secrets
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from contextlib import contextmanager
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from integration_secrets import protect as protect_integration_secret, reveal as reveal_integration_secret


SCHEMA = """
CREATE TABLE IF NOT EXISTS waitlist (
    email TEXT PRIMARY KEY, company TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, company TEXT NOT NULL,
    salt BLOB NOT NULL, password_hash BLOB NOT NULL, google_sub TEXT UNIQUE,
    auth_type TEXT NOT NULL DEFAULT 'password'
);
CREATE TABLE IF NOT EXISTS workspaces (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, created INTEGER NOT NULL,
    plan_code TEXT NOT NULL DEFAULT 'free'
);
CREATE TABLE IF NOT EXISTS workspace_members (
    workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
    role TEXT NOT NULL CHECK(role IN ('owner','admin','editor','viewer')),
    created INTEGER NOT NULL, PRIMARY KEY (workspace_id, user_id)
);
CREATE TABLE IF NOT EXISTS team_invites (
    token_hash BLOB PRIMARY KEY, workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    role TEXT NOT NULL CHECK(role IN ('admin','editor','viewer')),
    expires INTEGER NOT NULL, created_by INTEGER NOT NULL REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS integrations (
    workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    provider TEXT NOT NULL, config TEXT NOT NULL, secret BLOB NOT NULL,
    updated INTEGER NOT NULL, PRIMARY KEY (workspace_id, provider)
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash BLOB PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
    expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS drafts (
    owner INTEGER NOT NULL REFERENCES users(id), id TEXT NOT NULL, name TEXT NOT NULL,
    kind TEXT NOT NULL, contents TEXT NOT NULL, updated INTEGER NOT NULL,
    PRIMARY KEY (owner, id)
);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
    name TEXT NOT NULL, model TEXT NOT NULL, contents BLOB NOT NULL, created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS documents_owner ON documents (owner, created);
CREATE TABLE IF NOT EXISTS label_usage (
    workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    period TEXT NOT NULL, product_hash TEXT NOT NULL, created INTEGER NOT NULL,
    PRIMARY KEY (workspace_id, period, product_hash)
);
CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY, workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    actor INTEGER NOT NULL REFERENCES users(id), action TEXT NOT NULL, summary TEXT NOT NULL,
    created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS activity_workspace_created ON activity_log (workspace_id, created DESC);
CREATE TABLE IF NOT EXISTS workspace_profiles (
    id TEXT PRIMARY KEY, workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    scope TEXT NOT NULL CHECK(scope IN ('global','category','group','model')),
    scope_value TEXT NOT NULL, data TEXT NOT NULL, created_by INTEGER NOT NULL REFERENCES users(id),
    updated INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS profiles_workspace_scope ON workspace_profiles (workspace_id, scope, scope_value);
CREATE TABLE IF NOT EXISTS sku_history (
    id INTEGER PRIMARY KEY, workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    sku TEXT NOT NULL, draft_id TEXT NOT NULL, snapshot TEXT NOT NULL,
    actor INTEGER NOT NULL REFERENCES users(id), created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS sku_history_lookup ON sku_history (workspace_id, sku, created DESC);
CREATE TABLE IF NOT EXISTS supplier_requests (
    id TEXT PRIMARY KEY, workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    token_hash BLOB NOT NULL UNIQUE, supplier_email TEXT NOT NULL, products TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'requested' CHECK(status IN ('requested','submitted','closed')),
    expires INTEGER NOT NULL, created_by INTEGER NOT NULL REFERENCES users(id), created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS supplier_submissions (
    id INTEGER PRIMARY KEY, request_id TEXT NOT NULL REFERENCES supplier_requests(id),
    supplier_name TEXT NOT NULL, manufacturer TEXT NOT NULL, address TEXT NOT NULL,
    email TEXT NOT NULL, product_note TEXT NOT NULL, documents TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS supplier_workspace_created ON supplier_requests (workspace_id, created DESC);
CREATE TABLE IF NOT EXISTS baselinker_sync_jobs (
    id TEXT PRIMARY KEY, workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    inventory_id INTEGER NOT NULL, field_id INTEGER NOT NULL, items TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending','applied','partial','conflict')),
    created_by INTEGER NOT NULL REFERENCES users(id), created INTEGER NOT NULL, updated INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS admin_sessions (
    token_hash BLOB PRIMARY KEY, expires INTEGER NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS admin_audit (
    id INTEGER PRIMARY KEY, workspace_id INTEGER, action TEXT NOT NULL, summary TEXT NOT NULL,
    created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS admin_audit_created ON admin_audit (created DESC);
"""
PLAN_LIMITS = {"free": 2, "start": 50, "pro": 250, "business": 500}
PLAN_USER_LIMITS = {"free": 1, "start": 1, "pro": 3, "business": 10}


def load_google_client_id():
    configured = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    if configured:
        return configured
    try:
        return Path(__file__).with_name("google-client-id.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


GOOGLE_CLIENT_ID = load_google_client_id()
GPSR_ADMIN_TOKEN = os.environ.get("GPSR_ADMIN_TOKEN", "").strip()
EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
RECORD_ID = re.compile(r"[a-z0-9-]{16,64}")
SESSION_SECONDS = 12 * 60 * 60
DOCUMENT_LIMIT = 15 * 1024 * 1024
ARCHIVE_LIMIT = 1024 * 1024 * 1024


class APIError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


@contextmanager
def database(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with database(path) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(SCHEMA)
        document_columns = {row[1] for row in connection.execute("PRAGMA table_info(documents)")}
        if "expires" not in document_columns:
            connection.execute("ALTER TABLE documents ADD COLUMN expires TEXT NOT NULL DEFAULT ''")
        workspace_columns = {row[1] for row in connection.execute("PRAGMA table_info(workspaces)")}
        if "plan_code" not in workspace_columns:
            connection.execute("ALTER TABLE workspaces ADD COLUMN plan_code TEXT NOT NULL DEFAULT 'free'")
        user_columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        if "google_sub" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN google_sub TEXT")
        if "auth_type" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN auth_type TEXT NOT NULL DEFAULT 'password'")
            connection.execute("UPDATE users SET auth_type = 'google' WHERE google_sub IS NOT NULL")
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_google_sub ON users (google_sub) WHERE google_sub IS NOT NULL")
        # Existing pilot accounts each begin in their own private workspace.
        for user in connection.execute("SELECT id, company FROM users WHERE id NOT IN (SELECT user_id FROM workspace_members)").fetchall():
            workspace_id = connection.execute(
                "INSERT INTO workspaces (name, created) VALUES (?, ?)", (user["company"], int(time.time()))
            ).lastrowid
            connection.execute(
                "INSERT INTO workspace_members (workspace_id, user_id, role, created) VALUES (?, ?, 'owner', ?)",
                (workspace_id, user["id"], int(time.time())),
            )


def password_digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)


def digest_token(token):
    return hashlib.sha256(token.encode()).digest()


def clean(value, limit, required=True):
    if not isinstance(value, str) or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise APIError(400, "Sprawdź dane formularza.")
    value = value.strip()
    if (required and not value) or len(value) > limit:
        raise APIError(400, "Sprawdź długość wprowadzonych danych.")
    return value


def account_email(payload):
    email = clean(payload.get("email", ""), 254).casefold()
    if not EMAIL.fullmatch(email):
        raise APIError(400, "Podaj prawidłowy adres e-mail.")
    return email


def baselinker_order_preview(secret, days):
    """Fetch confirmed orders and keep only product fields needed by the label queue."""
    cursor = int(time.time()) - days * 24 * 60 * 60
    preview = []
    pages = 0
    has_more = False
    truncated = False
    while pages < 5:
        parameters = {"date_confirmed_from": cursor, "get_unconfirmed_orders": False}
        result = baselinker_call(secret, "getOrders", parameters)
        if result.get("status") != "SUCCESS":
            raise APIError(502, "BaseLinker nie zwrócił podglądu zamówień. Sprawdź dostęp API i uprawnienia tokenu.")
        orders = result.get("orders") or []
        if not isinstance(orders, list):
            raise APIError(502, "BaseLinker zwrócił nieoczekiwany format zamówień.")
        for order in orders:
            if not isinstance(order, dict):
                continue
            order_id = str(order.get("order_id", ""))[:50]
            try:
                confirmed_at = int(order.get("date_confirmed") or 0)
            except (TypeError, ValueError):
                confirmed_at = 0
            for product in order.get("products") or []:
                if not isinstance(product, dict):
                    continue
                try:
                    quantity = int(product.get("quantity") or 0)
                except (TypeError, ValueError):
                    quantity = 0
                if quantity <= 0:
                    continue
                sku = str(product.get("sku") or product.get("product_id") or "")[:80]
                ean = str(product.get("ean") or "")[:32]
                name = str(product.get("name") or "")[:200]
                variant = str(product.get("attributes") or "")[:250]
                if not sku and not name:
                    continue
                # Never return the raw order/customer object to the browser.
                preview.append({
                    "orderId": order_id, "source": str(order.get("order_source") or "")[:40],
                    "dateConfirmed": confirmed_at,
                    "model": sku, "ean": ean, "productName": name, "variant": variant, "quantity": quantity,
                })
                if len(preview) >= 500:
                    truncated = True
                    break
            if truncated:
                break
        pages += 1
        if truncated:
            break
        has_more = len(orders) == 100
        if not has_more or pages >= 5:
            break
        confirmed_dates = []
        for order in orders:
            if isinstance(order, dict):
                try:
                    confirmed_dates.append(int(order.get("date_confirmed") or 0))
                except (TypeError, ValueError):
                    pass
        last_confirmed = max(confirmed_dates, default=0)
        if last_confirmed < cursor:
            break
        cursor = last_confirmed + 1
    return {"items": preview, "pages": pages, "hasMore": has_more or truncated, "truncated": truncated}


def baselinker_call(secret, method, parameters=None):
    body = urlencode({"method": method, "parameters": json.dumps(parameters or {})}).encode()
    request = urllib.request.Request(
        "https://api.baselinker.com/connector.php", data=body,
        headers={"X-BLToken": secret, "Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read(2_000_000))
    if result.get("status") != "SUCCESS":
        raise APIError(502, "BaseLinker nie zwrócił danych. Sprawdź dostęp API i uprawnienia tokenu.")
    return result


def baselinker_catalogs(secret):
    result = baselinker_call(secret, "getInventories")
    return [{"id": str(item.get("inventory_id", ""))[:24], "name": str(item.get("name", "Katalog"))[:100],
             "language": str(item.get("default_language", ""))[:8]}
            for item in result.get("inventories", []) if isinstance(item, dict)]


def baselinker_catalog_page(secret, inventory_id, page):
    result = baselinker_call(secret, "getInventoryProductsList", {
        "inventory_id": inventory_id, "page": page, "include_variants": True,
        "filter_sort": "id ASC",
    })
    products = result.get("products") or {}
    if isinstance(products, dict):
        entries = products.values()
    elif isinstance(products, list):
        entries = products
    else:
        raise APIError(502, "BaseLinker zwrócił nieoczekiwany format katalogu.")
    items = []
    for product in entries:
        if not isinstance(product, dict):
            continue
        product_id = str(product.get("id") or product.get("product_id") or "")[:50]
        sku = str(product.get("sku") or "")[:80]
        ean = str(product.get("ean") or "")[:32]
        name = str(product.get("name") or "")[:200]
        if not product_id and not sku and not ean and not name:
            continue
        items.append({
            "id": product_id, "parentId": str(product.get("parent_id") or "")[:50],
            "model": sku or ean or product_id, "sku": sku, "ean": ean, "productName": name,
        })
        if len(items) >= 1000:
            break
    return items


def erli_catalog_page(secret, market, after=""):
    payload = {
        "pagination": {"sortField": "externalId", "order": "ASC", "limit": 50},
        "fields": ["externalId", "name", "sku", "ean", "externalVariantGroup"],
    }
    if after:
        payload["pagination"]["after"] = after
    request = urllib.request.Request(
        "https://erli.pl/svc/shop-api/products/_search", data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + secret, "X-ERLI-MARKET": market,
                 "User-Agent": "4IMPORT-GPSR-Pilot/1.0", "Content-Type": "application/json", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read(2_000_000))
    if not isinstance(result, list):
        raise APIError(502, "ERLI zwróciło nieoczekiwany format katalogu.")
    items = []
    for product in result[:50]:
        if not isinstance(product, dict):
            continue
        external_id = str(product.get("externalId") or "")[:100]
        sku = str(product.get("sku") or "")[:80]
        ean = str(product.get("ean") or "")[:32]
        name = str(product.get("name") or "")[:200]
        group = product.get("externalVariantGroup") or {}
        group_id = str(group.get("id") or "")[:100] if isinstance(group, dict) else ""
        if not external_id and not sku and not ean and not name:
            continue
        items.append({"id": external_id, "model": sku or ean or external_id, "sku": sku,
                      "ean": ean, "productName": name, "variantGroup": group_id})
    return items


def erli_order_preview(secret, market):
    request = urllib.request.Request(
        "https://erli.pl/svc/shop-api/inbox",
        headers={"Authorization": "Bearer " + secret, "X-ERLI-MARKET": market,
                 "User-Agent": "4IMPORT-GPSR-Pilot/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        messages = json.loads(response.read(2_000_000))
    if not isinstance(messages, list):
        raise APIError(502, "ERLI zwróciło nieoczekiwany format skrzynki zdarzeń.")
    items = []
    for message in messages[:500]:
        if not isinstance(message, dict):
            continue
        order = message.get("payload") or {}
        if not isinstance(order, dict) or not isinstance(order.get("items"), list):
            continue
        order_id = str(order.get("id") or order.get("externalOrderId") or "")[:100]
        for product in order["items"]:
            if not isinstance(product, dict):
                continue
            try:
                quantity = int(product.get("quantity") or 0)
            except (TypeError, ValueError):
                quantity = 0
            if quantity <= 0:
                continue
            sku = str(product.get("sku") or product.get("externalId") or "")[:80]
            ean = str(product.get("ean") or "")[:32]
            name = str(product.get("name") or "")[:200]
            if not sku and not ean and not name:
                continue
            items.append({"orderId": order_id, "status": str(order.get("status") or "")[:40],
                          "source": "ERLI", "model": sku or ean,
                          "ean": ean, "productName": name, "quantity": quantity})
            if len(items) >= 500:
                break
        if len(items) >= 500:
            break
    return {"items": items, "eventsFetched": len(messages[:500]), "hasMore": len(messages) >= 500}


class PilotServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, db_path, page, workspace, invite):
        self.db_path = db_path
        self.page = page
        self.workspace = workspace
        self.invite = invite
        self.attempts = defaultdict(deque)
        self.attempt_lock = Lock()
        super().__init__(("127.0.0.1", port), Handler)

    def throttle(self, key, limit):
        now = time.monotonic()
        with self.attempt_lock:
            attempts = self.attempts[key]
            while attempts and attempts[0] <= now - 300:
                attempts.popleft()
            if len(attempts) >= limit:
                raise APIError(429, "Zbyt wiele prób. Spróbuj ponownie za kilka minut.")
            attempts.append(now)


class Handler(BaseHTTPRequestHandler):
    server: PilotServer

    def respond(self, status, contents, content_type, headers=()):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(contents)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(contents)

    def reply(self, data, status=200, headers=()):
        self.respond(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8", headers)

    def guard_host(self):
        port = self.server.server_port
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            raise APIError(403, "Ten serwer pilota działa tylko lokalnie.")
        if self.command in {"POST", "PUT"} and self.headers.get("Origin") != "http://" + self.headers["Host"]:
            raise APIError(403, "Żądanie musi pochodzić ze strony pilota.")

    def read_body(self, limit):
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise APIError(400, "Nieprawidłowy rozmiar danych.") from None
        if size < 1:
            raise APIError(400, "Brak danych.")
        if size > limit:
            raise APIError(413, "Dane przekraczają dopuszczalny rozmiar.")
        content = self.rfile.read(size)
        if len(content) != size:
            raise APIError(400, "Nie odczytano wszystkich danych.")
        return content

    def json_body(self, limit=16384):
        if self.headers.get_content_type() != "application/json":
            raise APIError(415, "Wymagany jest formularz JSON.")
        try:
            result = json.loads(self.read_body(limit))
        except (ValueError, RecursionError):
            raise APIError(400, "Nieprawidłowy JSON.") from None
        if not isinstance(result, dict):
            raise APIError(400, "Nieprawidłowy formularz.")
        return result

    def session_token(self):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        return jar["gpsr_session"].value if "gpsr_session" in jar else ""

    def current_user(self, connection):
        token = self.session_token()
        if not token:
            return None
        return connection.execute(
            """SELECT users.id, users.email, users.auth_type, workspaces.name AS company, workspaces.plan_code,
                      workspace_members.workspace_id, workspace_members.role FROM users
               JOIN sessions ON sessions.owner = users.id
               JOIN workspace_members ON workspace_members.user_id = users.id
               JOIN workspaces ON workspaces.id = workspace_members.workspace_id
               WHERE token_hash = ? AND expires > ?""",
            (digest_token(token), int(time.time())),
        ).fetchone()

    def current_admin(self, connection):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        token = jar["gpsr_admin"].value if "gpsr_admin" in jar else ""
        if not token:
            return False
        return connection.execute(
            "SELECT 1 FROM admin_sessions WHERE token_hash = ? AND expires > ?",
            (digest_token(token), int(time.time())),
        ).fetchone() is not None

    def log_admin_action(self, connection, workspace_id, action, summary):
        connection.execute(
            "INSERT INTO admin_audit (workspace_id, action, summary, created) VALUES (?, ?, ?, ?)",
            (workspace_id, action, summary, int(time.time())),
        )

    def start_session(self, connection, owner):
        now = int(time.time())
        token = secrets.token_urlsafe(32)
        connection.execute("DELETE FROM sessions WHERE expires <= ?", (now,))
        previous = self.session_token()
        if previous:
            connection.execute("DELETE FROM sessions WHERE token_hash = ?", (digest_token(previous),))
        connection.execute("INSERT INTO sessions VALUES (?, ?, ?)", (digest_token(token), owner, now + SESSION_SECONDS))
        return f"gpsr_session={token}; Path=/; Max-Age={SESSION_SECONDS}; HttpOnly; SameSite=Strict"

    def handle_account(self, connection, register):
        self.server.throttle("auth", 20)
        payload = self.json_body()
        email = account_email(payload)
        password = payload.get("password", "")
        if not isinstance(password, str) or not 1 <= len(password) <= 128:
            raise APIError(400, "Sprawdź hasło.")
        if register:
            invite = clean(payload.get("invite", ""), 128, required=False)
            pilot_invite = secrets.compare_digest(invite.encode(), self.server.invite.encode())
            team_invite = connection.execute(
                "SELECT * FROM team_invites WHERE token_hash = ? AND expires > ?",
                (digest_token(invite), int(time.time())),
            ).fetchone() if invite else None
            if invite and not pilot_invite and not team_invite:
                raise APIError(403, "Kod zaproszenia jest nieprawidłowy lub wygasł.")
            if len(password) < 8:
                raise APIError(400, "Hasło musi zawierać co najmniej 8 znaków.")
            company = clean(payload.get("company", ""), 120, required=False) or "Moja firma"
            salt = secrets.token_bytes(16)
            try:
                owner = connection.execute(
                    "INSERT INTO users (email, company, salt, password_hash) VALUES (?, ?, ?, ?)",
                    (email, company, salt, password_digest(password, salt)),
                ).lastrowid
            except sqlite3.IntegrityError:
                raise APIError(409, "Konto z tym adresem już istnieje.") from None
            if team_invite:
                workspace_id = team_invite["workspace_id"]
                company = connection.execute("SELECT name FROM workspaces WHERE id = ?", (workspace_id,)).fetchone()[0]
                connection.execute("UPDATE users SET company = ? WHERE id = ?", (company, owner))
                connection.execute("DELETE FROM team_invites WHERE token_hash = ?", (digest_token(invite),))
                connection.execute(
                    "INSERT INTO workspace_members (workspace_id, user_id, role, created) VALUES (?, ?, ?, ?)",
                    (workspace_id, owner, team_invite["role"], int(time.time())),
                )
            else:
                workspace_id = connection.execute(
                    "INSERT INTO workspaces (name, created) VALUES (?, ?)", (company, int(time.time()))
                ).lastrowid
                connection.execute(
                    "INSERT INTO workspace_members (workspace_id, user_id, role, created) VALUES (?, ?, 'owner', ?)",
                    (workspace_id, owner, int(time.time())),
                )
        else:
            row = connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            check = password_digest(password, row["salt"] if row else b"\0" * 16)
            if not row or not secrets.compare_digest(check, row["password_hash"]):
                raise APIError(401, "Nieprawidłowy e-mail lub hasło.")
            owner, company = row["id"], row["company"]
        cookie = self.start_session(connection, owner)
        connection.commit()
        self.reply({"email": email, "company": company}, 201 if register else 200, [("Set-Cookie", cookie)])

    def handle_google_login(self, connection):
        if not GOOGLE_CLIENT_ID:
            raise APIError(503, "Google Sign-In nie jest skonfigurowany. Ustaw GOOGLE_CLIENT_ID dla witryny HTTPS.")
        payload = self.json_body()
        credential = payload.get("credential") if isinstance(payload, dict) else None
        if not isinstance(credential, str) or not credential or len(credential) > 12000:
            raise APIError(400, "Nie otrzymano tokenu Google.")
        origin = urlsplit(self.headers.get("Origin", ""))
        request_host = self.headers.get("Host", "").casefold()
        local_origin = origin.scheme == "http" and origin.hostname in ("127.0.0.1", "localhost")
        if origin.netloc.casefold() != request_host or not (origin.scheme == "https" or local_origin):
            raise APIError(403, "Nieprawidłowe źródło logowania Google.")
        try:
            from google.auth.transport.requests import Request as GoogleRequest
            from google.oauth2 import id_token
        except ImportError:
            raise APIError(503, "Brakuje biblioteki google-auth. Zainstaluj zależności Google Sign-In przed uruchomieniem.") from None
        try:
            claims = id_token.verify_oauth2_token(credential, GoogleRequest(), GOOGLE_CLIENT_ID)
        except ValueError:
            raise APIError(401, "Token Google jest nieprawidłowy lub wygasł.") from None
        except Exception:
            raise APIError(503, "Nie udało się sprawdzić podpisu tokenu Google. Spróbuj ponownie.") from None
        issuer = claims.get("iss")
        if (claims.get("aud") != GOOGLE_CLIENT_ID or issuer not in ("accounts.google.com", "https://accounts.google.com")
                or int(claims.get("exp", 0)) <= int(time.time())
                or str(claims.get("email_verified", "")).casefold() != "true"):
            raise APIError(401, "Token Google jest nieprawidłowy lub wygasł.")
        subject = clean(str(claims.get("sub", "")), 255)
        email = account_email({"email": claims.get("email", "")})
        row = connection.execute("SELECT id, company, google_sub FROM users WHERE email = ?", (email,)).fetchone()
        if row:
            if row["google_sub"] and row["google_sub"] != subject:
                raise APIError(409, "To konto e-mail jest już połączone z innym kontem Google.")
            if not row["google_sub"]:
                connection.execute("UPDATE users SET google_sub = ? WHERE id = ?", (subject, row["id"]))
            owner, company = row["id"], row["company"]
        else:
            salt = secrets.token_bytes(16)
            random_password = secrets.token_urlsafe(48)
            company = clean(str(claims.get("name") or email.split("@", 1)[0]), 120)
            owner = connection.execute(
                "INSERT INTO users (email, company, salt, password_hash, google_sub, auth_type) VALUES (?, ?, ?, ?, ?, 'google')",
                (email, company, salt, password_digest(random_password, salt), subject),
            ).lastrowid
            workspace_id = connection.execute(
                "INSERT INTO workspaces (name, created) VALUES (?, ?)", (company, int(time.time())
            )).lastrowid
            connection.execute(
                "INSERT INTO workspace_members (workspace_id, user_id, role, created) VALUES (?, ?, 'owner', ?)",
                (workspace_id, owner, int(time.time())),
            )
        cookie = self.start_session(connection, owner)
        connection.commit()
        self.reply({"email": email, "company": company}, 200, [("Set-Cookie", cookie)])

    def handle_draft(self, connection, user, identifier):
        if not RECORD_ID.fullmatch(identifier):
            raise APIError(404, "Nie znaleziono projektu.")
        if self.command == "GET":
            row = connection.execute(
                """SELECT drafts.owner, drafts.name, drafts.kind, drafts.contents, drafts.updated
                   FROM drafts JOIN workspace_members ON workspace_members.user_id = drafts.owner
                   WHERE workspace_members.workspace_id = ? AND drafts.id = ?""",
                (user["workspace_id"], identifier),
            ).fetchone()
            if not row:
                raise APIError(404, "Nie znaleziono projektu.")
            self.reply({"id": identifier, "name": row["name"], "kind": row["kind"],
                        "snapshot": json.loads(row["contents"]), "updated": row["updated"]})
            return
        payload = self.json_body(3 * 1024 * 1024)
        if user["role"] not in ("owner", "admin", "editor"):
            raise APIError(403, "Masz dostęp tylko do odczytu.")
        name = clean(payload.get("name", ""), 120)
        snapshot = payload.get("snapshot")
        kind = payload.get("kind")
        if kind not in ("single", "batch", "contacts") or not isinstance(snapshot, dict) or snapshot.get("version") != 1:
            raise APIError(400, "Nieprawidłowy format projektu.")
        updated = int(time.time() * 1000)
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """SELECT drafts.owner, drafts.updated FROM drafts
               JOIN workspace_members ON workspace_members.user_id = drafts.owner
               WHERE workspace_members.workspace_id = ? AND drafts.id = ?""",
            (user["workspace_id"], identifier),
        ).fetchone()
        if row and row["updated"] != payload.get("updated"):
            raise APIError(409, "Projekt został zmieniony w innej karcie. Wczytaj jego najnowszą wersję i spróbuj ponownie.")
        if not row and payload.get("updated") is not None:
            raise APIError(409, "Wczytaj bieżący projekt przed aktualizacją.")
        if row:
            updated = max(updated, row["updated"] + 1)
        connection.execute(
            """INSERT INTO drafts VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(owner, id) DO UPDATE SET name=excluded.name, kind=excluded.kind,
               contents=excluded.contents, updated=excluded.updated""",
            (row["owner"] if row else user["id"], identifier, name, kind, json.dumps(snapshot, ensure_ascii=False), updated),
        )
        if kind == "batch":
            for item in snapshot.get("items", [])[:500]:
                if not isinstance(item, dict):
                    continue
                sku = clean(str(item.get("model") or item.get("sku") or ""), 80, required=False).casefold()
                if not sku:
                    continue
                history_snapshot = {"name": name, "form": snapshot.get("form", {}), "item": item}
                connection.execute(
                    "INSERT INTO sku_history (workspace_id, sku, draft_id, snapshot, actor, created) VALUES (?, ?, ?, ?, ?, ?)",
                    (user["workspace_id"], sku, identifier, json.dumps(history_snapshot, ensure_ascii=False), user["id"], updated // 1000),
                )
        connection.commit()
        self.reply({"id": identifier, "updated": updated})

    def dispatch_admin(self, connection, method, path, query):
        if method == "GET" and path == "/api/admin/summary":
            self.reply({
                "users": connection.execute("SELECT count(*) FROM users").fetchone()[0],
                "workspaces": connection.execute("SELECT count(*) FROM workspaces").fetchone()[0],
                "drafts": connection.execute("SELECT count(*) FROM drafts").fetchone()[0],
                "pending_suppliers": connection.execute("SELECT count(*) FROM supplier_requests WHERE status = 'requested'").fetchone()[0],
                "pending_syncs": connection.execute("SELECT count(*) FROM baselinker_sync_jobs WHERE status IN ('pending','partial')").fetchone()[0],
            })
            return
        if method == "GET" and path == "/api/admin/workspaces":
            rows = connection.execute(
                """SELECT workspaces.id, workspaces.name, workspaces.plan_code, workspaces.created,
                   (SELECT count(*) FROM workspace_members WHERE workspace_id = workspaces.id) AS members,
                   (SELECT count(*) FROM drafts JOIN workspace_members ON workspace_members.user_id = drafts.owner
                    WHERE workspace_members.workspace_id = workspaces.id) AS drafts,
                   (SELECT users.email FROM workspace_members JOIN users ON users.id = workspace_members.user_id
                    WHERE workspace_members.workspace_id = workspaces.id AND workspace_members.role = 'owner' LIMIT 1) AS owner_email
                   FROM workspaces ORDER BY workspaces.created DESC LIMIT 1000"""
            )
            self.reply([dict(row) for row in rows])
            return
        if method == "GET" and path == "/api/admin/audit":
            rows = connection.execute(
                "SELECT id, workspace_id, action, summary, created FROM admin_audit ORDER BY id DESC LIMIT 200"
            )
            self.reply([dict(row) for row in rows])
            return
        if method == "GET" and path.startswith("/api/admin/workspaces/"):
            parts = path.strip("/").split("/")
            if len(parts) == 4 and parts[3].isdigit():
                workspace_id = int(parts[3])
                workspace = connection.execute("SELECT id, name, plan_code, created FROM workspaces WHERE id = ?", (workspace_id,)).fetchone()
                if not workspace:
                    raise APIError(404, "Nie znaleziono firmy.")
                members = connection.execute(
                    """SELECT users.id, users.email, users.auth_type, workspace_members.role, workspace_members.created
                       FROM workspace_members JOIN users ON users.id = workspace_members.user_id
                       WHERE workspace_members.workspace_id = ? ORDER BY workspace_members.created""", (workspace_id,)
                )
                drafts = connection.execute(
                    """SELECT drafts.id, drafts.name, drafts.kind, drafts.updated, drafts.owner, users.email AS owner_email
                       FROM drafts JOIN workspace_members ON workspace_members.user_id = drafts.owner
                       JOIN users ON users.id = drafts.owner WHERE workspace_members.workspace_id = ?
                       ORDER BY drafts.updated DESC LIMIT 500""", (workspace_id,)
                )
                documents = connection.execute(
                    """SELECT documents.id, documents.name, documents.model, documents.created,
                              length(documents.contents) AS size, users.email AS uploaded_by
                       FROM documents JOIN workspace_members ON workspace_members.user_id = documents.owner
                       JOIN users ON users.id = documents.owner WHERE workspace_members.workspace_id = ?
                       ORDER BY documents.created DESC LIMIT 500""", (workspace_id,)
                )
                activities = connection.execute(
                    """SELECT activity_log.action, activity_log.summary, activity_log.created, users.email
                       FROM activity_log JOIN users ON users.id = activity_log.actor
                       WHERE activity_log.workspace_id = ? ORDER BY activity_log.id DESC LIMIT 100""", (workspace_id,)
                )
                integrations = connection.execute(
                    "SELECT provider, updated, config FROM integrations WHERE workspace_id = ? ORDER BY provider", (workspace_id,)
                )
                self.reply({"workspace": dict(workspace), "members": [dict(row) for row in members],
                            "drafts": [dict(row) for row in drafts], "documents": [dict(row) for row in documents],
                            "activities": [dict(row) for row in activities],
                            "integrations": [{**dict(row), "config": json.loads(row["config"])} for row in integrations]})
                return
        if path.startswith("/api/admin/drafts/"):
            parts = path.strip("/").split("/")
            if len(parts) != 5 or not parts[3].isdigit() or not RECORD_ID.fullmatch(parts[4]):
                raise APIError(404, "Nie znaleziono projektu.")
            owner_id, identifier = int(parts[3]), parts[4]
            row = connection.execute(
                """SELECT drafts.*, workspace_members.workspace_id FROM drafts
                   JOIN workspace_members ON workspace_members.user_id = drafts.owner
                   WHERE drafts.owner = ? AND drafts.id = ?""", (owner_id, identifier)
            ).fetchone()
            if not row:
                raise APIError(404, "Nie znaleziono projektu.")
            if method == "GET":
                self.reply({"id": row["id"], "name": row["name"], "kind": row["kind"],
                            "snapshot": json.loads(row["contents"]), "updated": row["updated"], "owner": owner_id})
                return
            if method == "PUT":
                payload = self.json_body(3 * 1024 * 1024)
                name = clean(payload.get("name", ""), 120)
                kind = payload.get("kind")
                snapshot = payload.get("snapshot")
                if kind not in ("single", "batch", "contacts") or not isinstance(snapshot, dict) or snapshot.get("version") != 1:
                    raise APIError(400, "Nieprawidłowa wersja projektu.")
                if payload.get("updated") != row["updated"]:
                    raise APIError(409, "Projekt został zmieniony po jego otwarciu. Wczytaj najnowszą wersję i ponów edycję.")
                updated = max(int(time.time() * 1000), row["updated"] + 1)
                connection.execute("UPDATE drafts SET name = ?, kind = ?, contents = ?, updated = ? WHERE owner = ? AND id = ?",
                                   (name, kind, json.dumps(snapshot, ensure_ascii=False), updated, owner_id, identifier))
                self.log_admin_action(connection, row["workspace_id"], "Edycja projektu", f"Zmieniono projekt {identifier} ({kind}).")
                if kind == "batch":
                    for item in snapshot.get("items", [])[:500]:
                        if isinstance(item, dict):
                            sku = clean(str(item.get("model") or ""), 80, required=False).casefold()
                            if sku:
                                connection.execute("INSERT INTO sku_history (workspace_id, sku, draft_id, snapshot, actor, created) VALUES (?, ?, ?, ?, ?, ?)",
                                                   (row["workspace_id"], sku, identifier, json.dumps({"name": name, "form": snapshot.get("form", {}), "item": item}, ensure_ascii=False), owner_id, updated // 1000))
                connection.commit()
                self.reply({"id": identifier, "updated": updated})
                return
            if method == "DELETE":
                connection.execute("DELETE FROM drafts WHERE owner = ? AND id = ?", (owner_id, identifier))
                self.log_admin_action(connection, row["workspace_id"], "Usunięcie projektu", f"Usunięto projekt {identifier}.")
                connection.commit()
                self.reply({"deleted": True})
                return
        if method == "PUT" and path.startswith("/api/admin/workspaces/") and path.endswith("/plan"):
            parts = path.strip("/").split("/")
            if len(parts) != 5 or not parts[3].isdigit():
                raise APIError(404, "Nie znaleziono firmy.")
            workspace_id = int(parts[3])
            payload = self.json_body(2048)
            plan = payload.get("plan")
            if plan not in PLAN_LIMITS:
                raise APIError(400, "Nieznany pakiet.")
            cursor = connection.execute("UPDATE workspaces SET plan_code = ? WHERE id = ?", (plan, workspace_id))
            if not cursor.rowcount:
                raise APIError(404, "Nie znaleziono firmy.")
            self.log_admin_action(connection, workspace_id, "Zmiana pakietu", "Pakiet zmieniono na " + plan + ".")
            connection.commit()
            self.reply({"saved": True, "plan": plan})
            return
        if method == "PUT" and path.startswith("/api/admin/members/") and path.endswith("/role"):
            parts = path.strip("/").split("/")
            if len(parts) != 5 or not parts[3].isdigit():
                raise APIError(404, "Nie znaleziono użytkownika.")
            user_id = int(parts[3])
            payload = self.json_body(2048)
            role = payload.get("role")
            workspace_id = payload.get("workspaceId")
            if role not in ("owner", "admin", "editor", "viewer") or not isinstance(workspace_id, int):
                raise APIError(400, "Wybierz prawidłową rolę i firmę.")
            cursor = connection.execute("UPDATE workspace_members SET role = ? WHERE workspace_id = ? AND user_id = ?",
                                        (role, workspace_id, user_id))
            if not cursor.rowcount:
                raise APIError(404, "Użytkownik nie należy do wybranej firmy.")
            self.log_admin_action(connection, workspace_id, "Zmiana uprawnień", f"Rola użytkownika {user_id} ustawiona na {role}.")
            connection.commit()
            self.reply({"saved": True})
            return
        if method == "GET" and path.startswith("/api/admin/history"):
            try:
                workspace_id = int(query.get("workspace_id", [""])[0])
            except (TypeError, ValueError):
                raise APIError(400, "Wybierz firmę.") from None
            sku = clean(query.get("sku", [""])[0], 80).casefold()
            rows = connection.execute(
                """SELECT sku_history.sku, sku_history.draft_id, sku_history.snapshot, sku_history.created, users.email AS changed_by
                   FROM sku_history JOIN users ON users.id = sku_history.actor
                   WHERE sku_history.workspace_id = ? AND sku_history.sku = ? ORDER BY sku_history.created DESC LIMIT 100""",
                (workspace_id, sku),
            )
            self.reply([{**dict(row), "snapshot": json.loads(row["snapshot"])} for row in rows])
            return
        if path.startswith("/api/admin/documents/"):
            identifier = path.removeprefix("/api/admin/documents/")
            row = connection.execute(
                """SELECT documents.contents, documents.name, workspace_members.workspace_id FROM documents
                   JOIN workspace_members ON workspace_members.user_id = documents.owner WHERE documents.id = ?""",
                (identifier,),
            ).fetchone()
            if not row:
                raise APIError(404, "Nie znaleziono dokumentu.")
            if method == "GET":
                filename = re.sub(r"[^A-Za-z0-9._-]", "_", row["name"])
                self.respond(200, row["contents"], "application/pdf", [("Content-Disposition", f'attachment; filename="{filename}"')])
                return
            if method == "DELETE":
                connection.execute("DELETE FROM documents WHERE id = ?", (identifier,))
                self.log_admin_action(connection, row["workspace_id"], "Usunięcie dokumentu", "Usunięto dokument " + identifier + ".")
                connection.commit()
                self.reply({"deleted": True})
                return
        raise APIError(404, "Nie znaleziono operacji administracyjnej.")

    def dispatch(self):
        self.guard_host()
        parsed = urlsplit(self.path)
        path, method = parsed.path, self.command
        gpsr_prefix = ""
        if method == "GET" and path == "/gpsr":
            target = "/gpsr/" + ("?" + parsed.query if parsed.query else "")
            self.respond(308, b"", "text/plain; charset=utf-8", [("Location", target)])
            return
        if path.startswith("/gpsr/"):
            gpsr_prefix = "/gpsr"
            path = path[5:]
        if method == "GET" and path in ("/", "/index.html"):
            self.respond(200, self.server.page.read_bytes(), "text/html; charset=utf-8")
            return
        if method == "GET" and path == "/gpsr-demo.html":
            account_page = self.server.page.parent / "gpsr-demo.html"
            if not account_page.is_file():
                self.reply({"error": "Nie znaleziono strony logowania."}, 404)
                return
            self.respond(200, account_page.read_bytes(), "text/html; charset=utf-8")
            return
        if method == "GET" and path in ("/GPSR-MACIERZ-REGUL.md", "/PILOT-CHECKLIST.md"):
            document = self.server.page.parent / path.lstrip("/")
            if not document.is_file():
                self.reply({"error": "Nie znaleziono dokumentu."}, 404)
                return
            self.respond(200, document.read_bytes(), "text/markdown; charset=utf-8")
            return
        if method == "GET" and path == "/supplier.html":
            page = self.server.page.parent / "supplier.html"
            if not page.is_file():
                self.reply({"error": "Nie znaleziono formularza dostawcy."}, 404)
                return
            self.respond(200, page.read_bytes(), "text/html; charset=utf-8")
            return
        if method == "GET" and path == "/admin":
            self.respond(303, b"", "text/plain", [("Location", gpsr_prefix + "/admin.html")])
            return
        if method == "GET" and path == "/admin.html":
            page = self.server.page.parent / "admin.html"
            if not page.is_file():
                self.reply({"error": "Nie znaleziono panelu administracyjnego."}, 404)
                return
            self.respond(200, page.read_bytes(), "text/html; charset=utf-8")
            return
        if method == "GET" and path == "/api/pilot":
            self.reply({"pilot": True})
            return
        with database(self.server.db_path) as connection:
            query = parse_qs(parsed.query)
            if method == "GET" and path == "/app":
                if self.current_user(connection):
                    self.respond(200, self.server.workspace.read_bytes(), "text/html; charset=utf-8")
                else:
                    panel = "batch" if query.get("tool") == ["batch"] else "workspace"
                    self.respond(303, b"", "text/plain", [("Location", f"{gpsr_prefix}/gpsr-demo.html?panel={panel}#konto")])
                return
            self.dispatch_api(connection, method, path, query)

    def dispatch_api(self, connection, method, path, query):
        if method == "GET" and path == "/api/admin/status":
            self.reply({"configured": len(GPSR_ADMIN_TOKEN) >= 32})
            return
        if method == "POST" and path == "/api/admin/login":
            self.server.throttle("admin-login", 5)
            if len(GPSR_ADMIN_TOKEN) < 32:
                raise APIError(503, "Panel admina wymaga konfiguracji GPSR_ADMIN_TOKEN (co najmniej 32 znaki) po stronie serwera.")
            payload = self.json_body(4096)
            token = payload.get("token", "")
            if not isinstance(token, str) or not secrets.compare_digest(token.encode("utf-8"), GPSR_ADMIN_TOKEN.encode("utf-8")):
                raise APIError(401, "Nieprawidłowy klucz administracyjny.")
            session = secrets.token_urlsafe(32)
            now = int(time.time())
            connection.execute("DELETE FROM admin_sessions WHERE expires <= ?", (now,))
            connection.execute("INSERT INTO admin_sessions (token_hash, expires, created) VALUES (?, ?, ?)",
                               (digest_token(session), now + 30 * 60, now))
            connection.commit()
            self.reply({"authenticated": True, "expires": now + 30 * 60}, headers=[("Set-Cookie", f"gpsr_admin={session}; Path=/; Max-Age=1800; HttpOnly; SameSite=Strict")])
            return
        if method == "POST" and path == "/api/admin/logout":
            jar = SimpleCookie(self.headers.get("Cookie", ""))
            token = jar["gpsr_admin"].value if "gpsr_admin" in jar else ""
            connection.execute("DELETE FROM admin_sessions WHERE token_hash = ?", (digest_token(token),))
            connection.commit()
            self.reply({"authenticated": False}, headers=[("Set-Cookie", "gpsr_admin=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")])
            return
        if path.startswith("/api/admin/"):
            if not self.current_admin(connection):
                raise APIError(401, "Zaloguj się do panelu administracyjnego.")
            self.dispatch_admin(connection, method, path, query)
            return
        if method == "GET" and path == "/api/supplier-request":
            token = clean(query.get("t", [""])[0], 128)
            row = connection.execute(
                """SELECT supplier_requests.id, supplier_requests.supplier_email, supplier_requests.products,
                          supplier_requests.status, supplier_requests.expires, workspaces.name AS company
                   FROM supplier_requests JOIN workspaces ON workspaces.id = supplier_requests.workspace_id
                   WHERE supplier_requests.token_hash = ?""", (digest_token(token),)
            ).fetchone()
            if not row or row["expires"] <= int(time.time()) or row["status"] != "requested":
                raise APIError(404, "Ten link jest nieprawidłowy, wykorzystany lub wygasł.")
            self.reply({"company": row["company"], "supplier_email": row["supplier_email"],
                        "products": json.loads(row["products"]), "expires": row["expires"]})
            return
        if method == "POST" and path == "/api/supplier-submit":
            payload = self.json_body(12000)
            token = clean(payload.get("token", ""), 128)
            request_row = connection.execute(
                "SELECT id, status, expires FROM supplier_requests WHERE token_hash = ?", (digest_token(token),)
            ).fetchone()
            if not request_row or request_row["status"] != "requested" or request_row["expires"] <= int(time.time()):
                raise APIError(404, "Ten link jest nieprawidłowy, wykorzystany lub wygasł.")
            self.server.throttle("supplier-submit:" + request_row["id"], 4)
            supplier_name = clean(payload.get("supplierName", ""), 160)
            manufacturer = clean(payload.get("manufacturer", ""), 160)
            address = clean(payload.get("address", ""), 240)
            email = account_email({"email": payload.get("email", "")})
            product_note = clean(payload.get("productNote", ""), 4000, required=False)
            documents = clean(payload.get("documents", ""), 1000, required=False)
            connection.execute(
                "INSERT INTO supplier_submissions (request_id, supplier_name, manufacturer, address, email, product_note, documents, created) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (request_row["id"], supplier_name, manufacturer, address, email, product_note, documents, int(time.time())),
            )
            connection.execute("UPDATE supplier_requests SET status = 'submitted' WHERE id = ?", (request_row["id"],))
            connection.commit()
            self.reply({"submitted": True})
            return
        if method == "POST" and path == "/api/waitlist":
            self.server.throttle("waitlist", 15)
            payload = self.json_body()
            email = account_email(payload)
            company = clean(payload.get("company", ""), 120)
            if payload.get("consent") is not True:
                raise APIError(400, "Potwierdź zgodę na kontakt w sprawie pilotażu.")
            connection.execute("INSERT OR IGNORE INTO waitlist VALUES (?, ?, ?)", (email, company, int(time.time())))
            connection.commit()
            self.reply({"saved": True}, 201)
            return
        if method == "POST" and path in ("/api/register", "/api/login"):
            self.handle_account(connection, path == "/api/register")
            return
        if method == "GET" and path == "/api/auth/google/config":
            self.reply({"clientId": GOOGLE_CLIENT_ID})
            return
        if method == "POST" and path == "/api/auth/google":
            self.handle_google_login(connection)
            return
        if method == "POST" and path == "/api/logout":
            self.json_body()
            connection.execute("DELETE FROM sessions WHERE token_hash = ?", (digest_token(self.session_token()),))
            connection.commit()
            self.reply({"saved": True}, headers=[("Set-Cookie", "gpsr_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")])
            return
        if not path.startswith("/api/"):
            raise APIError(404, "Nie znaleziono strony.")
        user = self.current_user(connection)
        if not user:
            raise APIError(401, "Zaloguj się do pilotażu.")
        owner = user["id"]
        if method == "GET" and path == "/api/me":
            plan = user["plan_code"] if user["plan_code"] in PLAN_LIMITS else "free"
            period = "lifetime" if plan == "free" else time.strftime("%Y-%m", time.gmtime())
            used = connection.execute(
                "SELECT count(*) FROM label_usage WHERE workspace_id = ? AND period = ?",
                (user["workspace_id"], period),
            ).fetchone()[0]
            self.reply({"email": user["email"], "company": user["company"], "role": user["role"],
                        "can_change_password": user["auth_type"] == "password",
                        "plan": plan, "labels_used": used, "labels_limit": PLAN_LIMITS[plan]})
        elif method == "POST" and path == "/api/account/password":
            self.server.throttle("password-change:" + str(owner), 8)
            payload = self.json_body(4096)
            current = payload.get("currentPassword", "")
            new_password = payload.get("newPassword", "")
            if not isinstance(current, str) or not 1 <= len(current) <= 128 or not isinstance(new_password, str) or len(new_password) < 8 or len(new_password) > 128:
                raise APIError(400, "Nowe hasło musi mieć od 8 do 128 znaków.")
            row = connection.execute("SELECT salt, password_hash FROM users WHERE id = ?", (owner,)).fetchone()
            check = password_digest(current, row["salt"] if row else b"\0" * 16)
            if not row or not secrets.compare_digest(check, row["password_hash"]):
                raise APIError(401, "Obecne hasło jest nieprawidłowe.")
            salt = secrets.token_bytes(16)
            connection.execute("UPDATE users SET salt = ?, password_hash = ? WHERE id = ?",
                               (salt, password_digest(new_password, salt), owner))
            connection.execute("UPDATE users SET auth_type = 'password' WHERE id = ?", (owner,))
            connection.execute("DELETE FROM sessions WHERE owner = ? AND token_hash != ?",
                               (owner, digest_token(self.session_token())))
            connection.execute("INSERT INTO activity_log (workspace_id, actor, action, summary, created) VALUES (?, ?, ?, ?, ?)",
                               (user["workspace_id"], owner, "Zmiana hasła", "Hasło zostało zmienione; pozostałe sesje wylogowano.", int(time.time())))
            connection.commit()
            self.reply({"saved": True})
        elif method == "GET" and path == "/api/activity":
            rows = connection.execute(
                """SELECT action, summary, created FROM activity_log
                   WHERE workspace_id = ? ORDER BY created DESC, id DESC LIMIT 50""",
                (user["workspace_id"],),
            )
            self.reply([dict(row) for row in rows])
        elif method == "POST" and path == "/api/activity":
            payload = self.json_body(2048)
            action = clean(payload.get("action", ""), 80)
            summary = clean(payload.get("summary", ""), 180, required=False)
            allowed = {"Podgląd etykiet", "Druk etykiet", "Eksport danych", "Wczytanie katalogu", "Sprawdzenie pozycji"}
            if action not in allowed:
                raise APIError(400, "Nieznany typ operacji.")
            connection.execute("INSERT INTO activity_log (workspace_id, actor, action, summary, created) VALUES (?, ?, ?, ?, ?)",
                               (user["workspace_id"], owner, action, summary, int(time.time())))
            connection.commit()
            self.reply({"saved": True}, 201)
        elif method == "GET" and path == "/api/profiles":
            rows = connection.execute(
                "SELECT id, scope, scope_value, data, updated FROM workspace_profiles WHERE workspace_id = ? ORDER BY scope, scope_value",
                (user["workspace_id"],),
            )
            self.reply([{**dict(row), "data": json.loads(row["data"])} for row in rows])
        elif method == "POST" and path == "/api/profiles":
            if user["role"] not in ("owner", "admin", "editor"):
                raise APIError(403, "Masz dostęp tylko do odczytu.")
            payload = self.json_body(8192)
            scope = payload.get("scope")
            scope_value = clean(payload.get("scopeValue", "all" if scope == "global" else ""), 120, required=scope != "global")
            source_data = payload.get("data")
            allowed = {"supply", "manufacturer", "manufacturerAddress", "manufacturerEmail", "importer", "importerAddress", "importerEmail", "importerContact", "importerTax", "responsible", "responsibleAddress", "responsibleEmail"}
            if scope not in ("global", "category", "group", "model") or not isinstance(source_data, dict):
                raise APIError(400, "Wybierz prawidłowy poziom dziedziczenia i dane profilu.")
            data = {key: clean(value, 254, required=False) for key, value in source_data.items() if key in allowed and isinstance(value, str)}
            if not any(value for value in data.values()):
                raise APIError(400, "Profil nie zawiera wspólnych danych do zapisania.")
            identifier = secrets.token_hex(16)
            now = int(time.time())
            connection.execute(
                "INSERT INTO workspace_profiles (id, workspace_id, scope, scope_value, data, created_by, updated) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (identifier, user["workspace_id"], scope, scope_value, json.dumps(data, ensure_ascii=False), owner, now),
            )
            connection.commit()
            self.reply({"id": identifier, "scope": scope, "scope_value": scope_value, "data": data, "updated": now}, 201)
        elif method == "DELETE" and path.startswith("/api/profiles/"):
            if user["role"] not in ("owner", "admin", "editor"):
                raise APIError(403, "Masz dostęp tylko do odczytu.")
            identifier = path.removeprefix("/api/profiles/")
            deleted = connection.execute("DELETE FROM workspace_profiles WHERE id = ? AND workspace_id = ?", (identifier, user["workspace_id"]))
            if deleted.rowcount == 0:
                raise APIError(404, "Nie znaleziono profilu.")
            connection.commit()
            self.reply({"deleted": True})
        elif method == "GET" and path == "/api/product-history":
            sku = clean(query.get("sku", [""])[0], 80).casefold()
            rows = connection.execute(
                """SELECT sku_history.sku, sku_history.draft_id, sku_history.snapshot, sku_history.created, users.email AS changed_by
                   FROM sku_history JOIN users ON users.id = sku_history.actor
                   WHERE sku_history.workspace_id = ? AND sku_history.sku = ? ORDER BY sku_history.created DESC, sku_history.id DESC LIMIT 50""",
                (user["workspace_id"], sku),
            )
            self.reply([{**dict(row), "snapshot": json.loads(row["snapshot"])} for row in rows])
        elif method == "POST" and path == "/api/labels/consume":
            if user["role"] not in ("owner", "admin", "editor"):
                raise APIError(403, "Masz dostęp tylko do odczytu.")
            payload = self.json_body()
            keys = payload.get("productKeys") if isinstance(payload, dict) else None
            if not isinstance(keys, list) or not keys or len(keys) > 500:
                raise APIError(400, "Wybierz od 1 do 500 produktów.")
            product_hashes = set()
            for value in keys:
                key = clean(value, 240).casefold()
                product_hashes.add(hashlib.sha256(key.encode("utf-8")).hexdigest())
            plan = user["plan_code"] if user["plan_code"] in PLAN_LIMITS else "free"
            period = "lifetime" if plan == "free" else time.strftime("%Y-%m", time.gmtime())
            connection.execute("BEGIN IMMEDIATE")
            used = connection.execute(
                "SELECT count(*) FROM label_usage WHERE workspace_id = ? AND period = ?",
                (user["workspace_id"], period),
            ).fetchone()[0]
            existing = {row[0] for row in connection.execute(
                "SELECT product_hash FROM label_usage WHERE workspace_id = ? AND period = ?",
                (user["workspace_id"], period),
            )}
            new_hashes = product_hashes - existing
            limit = PLAN_LIMITS[plan]
            if used + len(new_hashes) > limit:
                raise APIError(402, f"Wykorzystano limit {limit} produktów w pakiecie {plan.title()}. Aby tworzyć kolejne etykiety, wybierz pakiet płatny w sekcji Pakiety.")
            connection.executemany(
                "INSERT OR IGNORE INTO label_usage (workspace_id, period, product_hash, created) VALUES (?, ?, ?, ?)",
                [(user["workspace_id"], period, key, int(time.time())) for key in new_hashes],
            )
            connection.execute("INSERT INTO activity_log (workspace_id, actor, action, summary, created) VALUES (?, ?, ?, ?, ?)",
                               (user["workspace_id"], owner, "Użycie etykiet", f"Nowe modele wykorzystane w limicie: {len(new_hashes)}.", int(time.time())))
            used += len(new_hashes)
            connection.commit()
            self.reply({"plan": plan, "used": used, "limit": limit, "remaining": limit - used})
        elif method == "GET" and path == "/api/integrations":
            rows = connection.execute(
                "SELECT provider, config, updated FROM integrations WHERE workspace_id = ? ORDER BY provider",
                (user["workspace_id"],),
            )
            configured = {row["provider"]: {"config": json.loads(row["config"]), "updated": row["updated"]}
                         for row in rows}
            self.reply({"providers": ["allegro", "amazon", "shopify", "erli", "baselinker"],
                        "configured": configured,
                        "notice": "W pilocie lokalnym tokeny ERLI/BaseLinker są szyfrowane Windows DPAPI. OAuth Allegro/Amazon/Shopify wymaga rejestracji aplikacji i publicznego callbacka HTTPS."})
        elif method == "POST" and path.startswith("/api/integrations/"):
            if user["plan_code"] != "business":
                raise APIError(402, "Integracje zewnętrzne są dostępne w pakiecie Business po uruchomieniu tych połączeń.")
            parts = path.strip("/").split("/")
            if len(parts) != 4 or parts[2] not in ("allegro", "amazon", "shopify", "erli", "baselinker"):
                raise APIError(404, "Nie znaleziono integracji.")
            provider, action = parts[2], parts[3]
            if action in ("save", "test", "disconnect") and user["role"] not in ("owner", "admin"):
                raise APIError(403, "Tylko właściciel lub administrator może zmieniać połączenia API firmy.")
            if action == "save":
                if provider not in ("erli", "baselinker"):
                    raise APIError(400, "Ten kanał wymaga OAuth i nie obsługuje ręcznego tokenu w pilocie.")
                payload = self.json_body(8192)
                secret = clean(payload.get("secret", ""), 4096)
                config = payload.get("config", {})
                if provider == "erli":
                    if not isinstance(config, dict) or config.get("market", "pl") not in ("pl", "de"):
                        raise APIError(400, "Wybierz obsługiwany rynek ERLI: PL lub DE.")
                    config = {"market": config.get("market", "pl")}
                else:
                    config = {}
                try:
                    ciphertext = protect_integration_secret(secret)
                except (OSError, RuntimeError) as error:
                    raise APIError(503, str(error)) from None
                connection.execute(
                    """INSERT INTO integrations (workspace_id, provider, config, secret, updated) VALUES (?, ?, ?, ?, ?)
                       ON CONFLICT(workspace_id, provider) DO UPDATE SET config=excluded.config, secret=excluded.secret, updated=excluded.updated""",
                    (user["workspace_id"], provider, json.dumps(config), ciphertext, int(time.time())),
                )
                connection.commit()
                self.reply({"saved": True, "provider": provider, "updated": int(time.time())}, 201)
            elif action in ("catalogs", "catalog-preview"):
                if provider not in ("baselinker", "erli") or (action == "catalogs" and provider != "baselinker"):
                    raise APIError(404, "Podgląd katalogu nie jest jeszcze dostępny dla tego kanału.")
                if user["role"] not in ("owner", "admin", "editor"):
                    raise APIError(403, "Tylko właściciel, administrator lub edytor katalogu może pobrać katalog.")
                self.server.throttle("integration-catalog:" + str(user["workspace_id"]), 12)
                row = connection.execute(
                    "SELECT config, secret FROM integrations WHERE workspace_id = ? AND provider = ?",
                    (user["workspace_id"], provider),
                ).fetchone()
                if not row:
                    raise APIError(404, "Najpierw zapisz klucz API tego kanału.")
                try:
                    secret = reveal_integration_secret(row["secret"])
                    if action == "catalogs":
                        self.reply({"catalogs": baselinker_catalogs(secret)})
                    elif provider == "baselinker":
                        payload = self.json_body(4096)
                        try:
                            inventory_id = int(payload.get("inventoryId", 0))
                            page = int(payload.get("page", 1))
                        except (TypeError, ValueError):
                            raise APIError(400, "Wybierz prawidłowy katalog i numer strony.") from None
                        if inventory_id < 1 or not 1 <= page <= 10000:
                            raise APIError(400, "Wybierz prawidłowy katalog i numer strony.")
                        allowed = {int(item["id"]) for item in baselinker_catalogs(secret) if item["id"].isdigit()}
                        if inventory_id not in allowed:
                            raise APIError(400, "Wybrany katalog nie jest dostępny na tym koncie BaseLinker.")
                        items = baselinker_catalog_page(secret, inventory_id, page)
                        self.reply({"items": items, "page": page, "hasMore": len(items) == 1000})
                    else:
                        payload = self.json_body(4096)
                        try:
                            after = clean(payload.get("after", ""), 100, required=False)
                        except (TypeError, ValueError):
                            raise APIError(400, "Nieprawidłowy kursor ERLI.") from None
                        market = json.loads(row["config"]).get("market", "pl")
                        items = erli_catalog_page(secret, market, after)
                        next_after = items[-1]["id"] if items else after
                        self.reply({"items": items, "after": next_after,
                                    "hasMore": len(items) == 50 and bool(next_after) and next_after != after})
                except APIError:
                    raise
                except urllib.error.HTTPError as error:
                    raise APIError(502, provider.upper() + " zwrócił HTTP " + str(error.code) + ". Sprawdź klucz i zakres uprawnień.") from None
                except (urllib.error.URLError, TimeoutError, ValueError, OSError):
                    raise APIError(502, "Nie udało się pobrać katalogu. Sprawdź klucz, internet i dostęp API.") from None
            elif action in ("fields", "sync-preview", "sync-apply"):
                if provider != "baselinker":
                    raise APIError(404, "Zatwierdzana synchronizacja jest przygotowana dla BaseLinker.")
                if user["role"] not in ("owner", "admin"):
                    raise APIError(403, "Tylko właściciel lub administrator może przygotować i zatwierdzić zapis w BaseLinker.")
                self.server.throttle("baselinker-sync:" + str(user["workspace_id"]), 8)
                saved = connection.execute(
                    "SELECT secret FROM integrations WHERE workspace_id = ? AND provider = 'baselinker'",
                    (user["workspace_id"],),
                ).fetchone()
                if not saved:
                    raise APIError(404, "Najpierw zapisz token BaseLinker.")
                secret = reveal_integration_secret(saved["secret"])
                payload = self.json_body(256 * 1024)
                try:
                    inventory_id = int(payload.get("inventoryId", 0))
                except (TypeError, ValueError):
                    raise APIError(400, "Wybierz prawidłowy katalog BaseLinker.") from None
                if inventory_id < 1:
                    raise APIError(400, "Wybierz prawidłowy katalog BaseLinker.")
                inventories = baselinker_catalogs(secret)
                if str(inventory_id) not in {entry["id"] for entry in inventories}:
                    raise APIError(400, "Wybrany katalog nie jest dostępny na tym koncie BaseLinker.")
                if action == "fields":
                    result = baselinker_call(secret, "getInventoryExtraFields", {"inventory_id": inventory_id})
                    fields = [{"id": str(field.get("extra_field_id", "")), "name": str(field.get("name", ""))[:120],
                               "kind": int(field.get("kind", -1)), "type": str(field.get("editor_type", ""))}
                              for field in result.get("extra_fields", []) if isinstance(field, dict)]
                    self.reply({"fields": fields})
                elif action == "sync-preview":
                    try:
                        field_id = int(payload.get("fieldId", 0))
                    except (TypeError, ValueError):
                        raise APIError(400, "Wybierz pole tekstowe BaseLinker.") from None
                    field_result = baselinker_call(secret, "getInventoryExtraFields", {"inventory_id": inventory_id})
                    field = next((entry for entry in field_result.get("extra_fields", [])
                                  if isinstance(entry, dict) and int(entry.get("extra_field_id", 0)) == field_id), None)
                    if not field or field.get("editor_type") != "text" or int(field.get("kind", -1)) != 1:
                        raise APIError(400, "Wybierz długie pole tekstowe BaseLinker (typ tekstowy, rodzaj 1), aby nie ucinać informacji GPSR.")
                    requested = payload.get("items")
                    if not isinstance(requested, list) or not 1 <= len(requested) <= 25:
                        raise APIError(400, "W jednym podglądzie wybierz od 1 do 25 zatwierdzonych produktów BaseLinker.")
                    normalized = []
                    seen = set()
                    for entry in requested:
                        if not isinstance(entry, dict):
                            raise APIError(400, "Nieprawidłowy produkt w podglądzie synchronizacji.")
                        try:
                            product_id = int(entry.get("productId", 0))
                        except (TypeError, ValueError):
                            raise APIError(400, "Brakuje identyfikatora produktu BaseLinker.") from None
                        sku = clean(entry.get("sku", ""), 80)
                        content = clean(entry.get("content", ""), 12000)
                        if product_id < 1 or product_id in seen:
                            raise APIError(400, "Identyfikatory BaseLinker muszą być prawidłowe i unikalne.")
                        seen.add(product_id)
                        normalized.append({"product_id": product_id, "sku": sku, "content": content, "status": "pending"})
                    current_result = baselinker_call(secret, "getInventoryProductsData", {
                        "inventory_id": inventory_id, "products": [entry["product_id"] for entry in normalized]})
                    current_products = current_result.get("products", {})
                    field_key = "extra_field_" + str(field_id)
                    for entry in normalized:
                        current = current_products.get(str(entry["product_id"])) or current_products.get(entry["product_id"])
                        if not isinstance(current, dict) or str(current.get("sku", "")).casefold() != entry["sku"].casefold():
                            raise APIError(409, "SKU w BaseLinker nie zgadza się z wybranym wierszem. Odśwież katalog i sprawdź pozycję.")
                        text_fields = current.get("text_fields") or {}
                        old_value = text_fields.get(field_key, "") if isinstance(text_fields, dict) else ""
                        if not isinstance(old_value, str):
                            raise APIError(409, "Wybrane pole zawiera format, którego podgląd nie może bezpiecznie nadpisać.")
                        entry["previous"] = old_value
                    identifier = secrets.token_hex(16)
                    now = int(time.time())
                    connection.execute(
                        "INSERT INTO baselinker_sync_jobs (id, workspace_id, inventory_id, field_id, items, status, created_by, created, updated) VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)",
                        (identifier, user["workspace_id"], inventory_id, field_id, json.dumps(normalized, ensure_ascii=False), owner, now, now),
                    )
                    connection.commit()
                    self.reply({"syncId": identifier, "field": str(field.get("name", "")),
                                "items": [{"productId": entry["product_id"], "sku": entry["sku"], "before": entry["previous"], "after": entry["content"]} for entry in normalized]})
                else:
                    sync_id = clean(payload.get("syncId", ""), 64)
                    if payload.get("confirm") is not True:
                        raise APIError(400, "Zaznacz jawne potwierdzenie synchronizacji.")
                    job = connection.execute(
                        "SELECT * FROM baselinker_sync_jobs WHERE id = ? AND workspace_id = ?",
                        (sync_id, user["workspace_id"]),
                    ).fetchone()
                    if not job or job["status"] not in ("pending", "partial"):
                        raise APIError(404, "Nie znaleziono oczekującej synchronizacji.")
                    items = json.loads(job["items"])
                    field_key = "extra_field_" + str(job["field_id"])
                    current_result = baselinker_call(secret, "getInventoryProductsData", {
                        "inventory_id": job["inventory_id"], "products": [entry["product_id"] for entry in items]})
                    current_products = current_result.get("products", {})
                    conflicts = []
                    for entry in items:
                        current = current_products.get(str(entry["product_id"])) or current_products.get(entry["product_id"])
                        actual = (current.get("text_fields") or {}).get(field_key, "") if isinstance(current, dict) else None
                        if actual not in (entry["previous"], entry["content"]):
                            conflicts.append(entry["sku"])
                        elif actual == entry["content"]:
                            entry["status"] = "applied"
                    if conflicts:
                        connection.execute("UPDATE baselinker_sync_jobs SET status = 'conflict', items = ?, updated = ? WHERE id = ?",
                                           (json.dumps(items, ensure_ascii=False), int(time.time()), sync_id))
                        connection.commit()
                        self.reply({"status": "conflict", "items": conflicts})
                        return
                    results = []
                    for entry in items:
                        if entry["status"] == "applied":
                            continue
                        try:
                            result = baselinker_call(secret, "addInventoryProduct", {
                                "inventory_id": job["inventory_id"], "product_id": entry["product_id"],
                                "text_fields": {field_key: entry["content"]},
                            })
                            entry["status"] = "applied"
                            entry.pop("error", None)
                            results.append({"sku": entry["sku"], "status": "applied", "productId": result.get("product_id")})
                        except Exception:
                            entry["status"] = "error"
                            entry["error"] = "BaseLinker nie potwierdził zapisu. Sprawdź katalog przed ponowną próbą."
                            results.append({"sku": entry["sku"], "status": "error", "message": entry["error"]})
                        status_value = "applied" if all(item["status"] == "applied" for item in items) else "partial"
                        connection.execute("UPDATE baselinker_sync_jobs SET status = ?, items = ?, updated = ? WHERE id = ?",
                                           (status_value, json.dumps(items, ensure_ascii=False), int(time.time()), sync_id))
                        connection.commit()
                    self.reply({"status": "applied" if all(item["status"] == "applied" for item in items) else "partial", "items": results})
            elif action == "orders-preview":
                if provider not in ("baselinker", "erli"):
                    raise APIError(404, "Podgląd zamówień nie jest jeszcze dostępny dla tego kanału.")
                if user["role"] not in ("owner", "admin", "editor"):
                    raise APIError(403, "Tylko właściciel, administrator lub edytor katalogu może pobrać podgląd.")
                self.server.throttle("integration-orders:" + str(user["workspace_id"]), 6)
                row = connection.execute(
                    "SELECT config, secret FROM integrations WHERE workspace_id = ? AND provider = ?",
                    (user["workspace_id"], provider),
                ).fetchone()
                if not row:
                    raise APIError(404, "Najpierw zapisz klucz API tego kanału.")
                try:
                    secret = reveal_integration_secret(row["secret"])
                    if provider == "baselinker":
                        payload = self.json_body(4096)
                        try:
                            days = int(payload.get("days", 7))
                        except (TypeError, ValueError):
                            raise APIError(400, "Wybierz zakres od 1 do 90 dni.") from None
                        if not 1 <= days <= 90:
                            raise APIError(400, "Wybierz zakres od 1 do 90 dni.")
                        result = baselinker_order_preview(secret, days)
                    else:
                        self.json_body(4096)
                        market = json.loads(row["config"]).get("market", "pl")
                        result = erli_order_preview(secret, market)
                    self.reply(result)
                except APIError:
                    raise
                except urllib.error.HTTPError as error:
                    raise APIError(502, provider.upper() + " zwrócił HTTP " + str(error.code) + ". Sprawdź klucz i zakres uprawnień.") from None
                except (urllib.error.URLError, TimeoutError, ValueError, OSError):
                    raise APIError(502, "Nie udało się pobrać podglądu zamówień. Sprawdź klucz, internet i dostęp API.") from None
            elif action == "test":
                self.server.throttle("integration-test:" + str(user["workspace_id"]), 20)
                row = connection.execute(
                    "SELECT config, secret FROM integrations WHERE workspace_id = ? AND provider = ?",
                    (user["workspace_id"], provider),
                ).fetchone()
                if not row:
                    raise APIError(404, "Najpierw zapisz klucz API.")
                try:
                    secret = reveal_integration_secret(row["secret"])
                    if provider == "baselinker":
                        body = urlencode({"method": "getOrderStatusList", "parameters": "{}"}).encode()
                        request = urllib.request.Request("https://api.baselinker.com/connector.php", data=body,
                            headers={"X-BLToken": secret, "Content-Type": "application/x-www-form-urlencoded"})
                        with urllib.request.urlopen(request, timeout=12) as response:
                            result = json.loads(response.read(65536))
                        if result.get("status") != "SUCCESS":
                            raise APIError(502, "BaseLinker odrzucił klucz lub metodę kontrolną.")
                    elif provider == "erli":
                        market = json.loads(row["config"]).get("market", "pl")
                        request = urllib.request.Request("https://erli.pl/svc/shop-api/inbox",
                            headers={"Authorization": "Bearer " + secret, "X-ERLI-MARKET": market,
                                     "User-Agent": "4IMPORT-GPSR-Pilot/1.0", "Accept": "application/json"})
                        with urllib.request.urlopen(request, timeout=12) as response:
                            response.read(1)  # probe only; do not save or return inbox/order contents
                    else:
                        raise APIError(400, "Ten kanał nie ma jeszcze aktywnego konektora.")
                except APIError:
                    raise
                except urllib.error.HTTPError as error:
                    raise APIError(502, provider.upper() + " zwrócił HTTP " + str(error.code) + ". Sprawdź klucz i dostęp API.") from None
                except (urllib.error.URLError, TimeoutError, ValueError, OSError):
                    raise APIError(502, "Nie udało się potwierdzić połączenia. Sprawdź token, internet i dostęp API.") from None
                connection.execute("UPDATE integrations SET updated = ? WHERE workspace_id = ? AND provider = ?",
                                   (int(time.time()), user["workspace_id"], provider))
                connection.commit()
                self.reply({"connected": True, "provider": provider, "checked": int(time.time())})
            elif action == "disconnect":
                connection.execute("DELETE FROM integrations WHERE workspace_id = ? AND provider = ?",
                                   (user["workspace_id"], provider))
                connection.commit()
                self.reply({"disconnected": True, "provider": provider})
            else:
                raise APIError(404, "Nie znaleziono operacji integracji.")
        elif method == "GET" and path == "/api/team":
            members = connection.execute(
                """SELECT users.email, workspace_members.role, workspace_members.created
                   FROM workspace_members JOIN users ON users.id = workspace_members.user_id
                   WHERE workspace_members.workspace_id = ? ORDER BY workspace_members.created, users.email""",
                (user["workspace_id"],),
            )
            self.reply({"members": [dict(row) for row in members], "role": user["role"]})
        elif method == "POST" and path == "/api/team/invites":
            if user["role"] not in ("owner", "admin"):
                raise APIError(403, "Tylko właściciel lub administrator może zapraszać osoby.")
            self.server.throttle("team-invite:" + str(owner), 12)
            payload = self.json_body()
            role = payload.get("role")
            if role not in ("admin", "editor", "viewer") or (user["role"] == "admin" and role == "admin"):
                raise APIError(400, "Wybierz prawidłową rolę dla zaproszenia.")
            token = secrets.token_urlsafe(24)
            plan = user["plan_code"] if user["plan_code"] in PLAN_USER_LIMITS else "free"
            members = connection.execute(
                "SELECT count(*) FROM workspace_members WHERE workspace_id = ?", (user["workspace_id"],)
            ).fetchone()[0]
            pending = connection.execute(
                "SELECT count(*) FROM team_invites WHERE workspace_id = ? AND expires > ?",
                (user["workspace_id"], int(time.time())),
            ).fetchone()[0]
            if members + pending >= PLAN_USER_LIMITS[plan]:
                raise APIError(402, f"Pakiet {plan.title()} obejmuje maksymalnie {PLAN_USER_LIMITS[plan]} użytkownika(ów). Wybierz wyższy pakiet, aby zaprosić zespół.")
            connection.execute(
                "INSERT INTO team_invites (token_hash, workspace_id, role, expires, created_by) VALUES (?, ?, ?, ?, ?)",
                (digest_token(token), user["workspace_id"], role, int(time.time()) + 7 * 24 * 60 * 60, owner),
            )
            connection.commit()
            self.reply({"invite": token, "role": role, "expires": int(time.time()) + 7 * 24 * 60 * 60}, 201)
        elif method == "GET" and path == "/api/supplier-requests":
            rows = connection.execute(
                """SELECT supplier_requests.id, supplier_requests.supplier_email, supplier_requests.products,
                          supplier_requests.status, supplier_requests.expires, supplier_requests.created,
                          supplier_submissions.supplier_name, supplier_submissions.manufacturer,
                          supplier_submissions.address, supplier_submissions.email,
                          supplier_submissions.product_note, supplier_submissions.documents,
                          supplier_submissions.created AS submitted
                   FROM supplier_requests LEFT JOIN supplier_submissions ON supplier_submissions.request_id = supplier_requests.id
                   WHERE supplier_requests.workspace_id = ? ORDER BY supplier_requests.created DESC LIMIT 100""",
                (user["workspace_id"],),
            )
            self.reply([{**dict(row), "products": json.loads(row["products"])} for row in rows])
        elif method == "POST" and path == "/api/supplier-requests":
            if user["role"] not in ("owner", "admin", "editor"):
                raise APIError(403, "Masz dostęp tylko do odczytu.")
            payload = self.json_body(12000)
            supplier_email = account_email({"email": payload.get("email", "")})
            products = payload.get("products")
            if not isinstance(products, list) or not 1 <= len(products) <= 100:
                raise APIError(400, "Wybierz od 1 do 100 modeli do prośby o dane.")
            product_keys = list(dict.fromkeys(clean(value, 80).strip() for value in products if isinstance(value, str)))
            if not product_keys:
                raise APIError(400, "Wybierz przynajmniej jeden SKU / model.")
            identifier = secrets.token_hex(16)
            token = secrets.token_urlsafe(32)
            expires = int(time.time()) + 14 * 24 * 60 * 60
            connection.execute(
                "INSERT INTO supplier_requests (id, workspace_id, token_hash, supplier_email, products, expires, created_by, created) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (identifier, user["workspace_id"], digest_token(token), supplier_email, json.dumps(product_keys, ensure_ascii=False), expires, owner, int(time.time())),
            )
            connection.commit()
            self.reply({"id": identifier, "token": token, "expires": expires, "products": product_keys}, 201)
        elif method == "POST" and path.startswith("/api/supplier-requests/") and path.endswith("/close"):
            if user["role"] not in ("owner", "admin", "editor"):
                raise APIError(403, "Masz dostęp tylko do odczytu.")
            identifier = path.removeprefix("/api/supplier-requests/").removesuffix("/close")
            cursor = connection.execute("UPDATE supplier_requests SET status = 'closed' WHERE id = ? AND workspace_id = ?", (identifier, user["workspace_id"]))
            if not cursor.rowcount:
                raise APIError(404, "Nie znaleziono prośby dostawcy.")
            connection.commit()
            self.reply({"closed": True})
        elif method == "GET" and path == "/api/drafts":
            rows = connection.execute(
                """SELECT drafts.id, drafts.name, drafts.kind, drafts.updated, users.email AS author
                   FROM drafts JOIN workspace_members ON workspace_members.user_id = drafts.owner
                   JOIN users ON users.id = drafts.owner
                   WHERE workspace_members.workspace_id = ? ORDER BY drafts.updated DESC""", (user["workspace_id"],)
            )
            self.reply([dict(row) for row in rows])
        elif method in ("GET", "PUT") and path.startswith("/api/drafts/"):
            self.handle_draft(connection, user, path.removeprefix("/api/drafts/"))
        elif method == "GET" and path == "/api/documents":
            rows = connection.execute(
                """SELECT documents.id, documents.name, documents.model, length(documents.contents) AS size,
                          documents.created, documents.expires, users.email AS uploaded_by
                   FROM documents JOIN workspace_members ON workspace_members.user_id = documents.owner
                   JOIN users ON users.id = documents.owner
                   WHERE workspace_members.workspace_id = ? ORDER BY documents.created DESC""", (user["workspace_id"],)
            )
            self.reply([dict(row) for row in rows])
        elif method == "POST" and path == "/api/documents":
            if user["role"] not in ("owner", "admin", "editor"):
                raise APIError(403, "Masz dostęp tylko do odczytu.")
            self.upload_document(connection, owner, query)
        elif method == "GET" and path.startswith("/api/documents/"):
            row = connection.execute(
                """SELECT documents.name, documents.contents FROM documents
                   JOIN workspace_members ON workspace_members.user_id = documents.owner
                   WHERE workspace_members.workspace_id = ? AND documents.id = ?""",
                (user["workspace_id"], path.removeprefix("/api/documents/")),
            ).fetchone()
            if not row:
                raise APIError(404, "Nie znaleziono dokumentu.")
            self.respond(200, row["contents"], "application/pdf",
                         [("Content-Disposition", "attachment; filename*=UTF-8''" + quote(row["name"], safe=""))])
        else:
            raise APIError(404, "Nie znaleziono funkcji.")

    def upload_document(self, connection, owner, query):
        name = clean(query.get("name", [""])[0], 150)
        model = clean(query.get("model", [""])[0], 80)
        expires = query.get("expires", [""])[0]
        if expires and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", expires):
            raise APIError(400, "Wpisz datę ważności w formacie RRRR-MM-DD.")
        if self.headers.get_content_type() != "application/pdf" or not name.lower().endswith(".pdf"):
            raise APIError(415, "Wybierz dokument PDF.")
        contents = self.read_body(DOCUMENT_LIMIT)
        if not contents.startswith(b"%PDF-"):
            raise APIError(400, "Plik nie ma nagłówka PDF.")
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute("SELECT coalesce(sum(length(contents)), 0) FROM documents WHERE owner = ?", (owner,)).fetchone()[0]
        if existing + len(contents) > ARCHIVE_LIMIT:
            raise APIError(413, "Archiwum osiągnęło 1 GB.")
        identifier = secrets.token_hex(16)
        connection.execute("INSERT INTO documents (id, owner, name, model, contents, created, expires) VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (identifier, owner, name, model, contents, int(time.time()), expires))
        connection.commit()
        self.reply({"id": identifier}, 201)

    def run_request(self):
        try:
            self.dispatch()
        except APIError as error:
            self.reply({"error": error.message}, error.status)
        except (BrokenPipeError, ConnectionResetError):
            pass

    do_GET = do_POST = do_PUT = run_request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", type=Path, default=Path(__file__).parent / "data" / "gpsr.sqlite3")
    package_root = Path(__file__).resolve().parent
    parser.add_argument("--page", type=Path, default=package_root / "index.html")
    parser.add_argument("--workspace", type=Path, default=package_root / "workspace.html")
    parser.add_argument("--invite")
    parser.add_argument("--export-waitlist", action="store_true")
    args = parser.parse_args()
    initialize(args.db)
    if args.export_waitlist:
        with database(args.db) as connection:
            writer = csv.writer(sys.stdout)
            writer.writerow(("email", "company", "created_unix"))
            for row in connection.execute("SELECT email, company, created FROM waitlist ORDER BY created"):
                writer.writerow(("'"+value if isinstance(value, str) and value.startswith(("=", "+", "-", "@")) else value for value in row))
        return
    if not args.page.is_file():
        parser.error("Nie znaleziono index.html. Wskaż stronę przez --page.")
    if not args.workspace.is_file():
        parser.error("Nie znaleziono workspace.html. Wskaż plik przez --workspace.")
    invite = args.invite or secrets.token_urlsafe(12)
    with PilotServer(args.port, args.db, args.page, args.workspace, invite) as server:
        print(f"Pilot: http://127.0.0.1:{server.server_port}/")
        print(f"Kod zaproszenia: {invite}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
