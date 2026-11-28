#!/usr/bin/env python3
"""Petstore mock API 靶场 (纯 Python stdlib，无第三方依赖).

A minimal REST API server used as a practice target for API test automation.
Runs on 127.0.0.1:8090.

Endpoints:
  GET    /pets            -> list pets (supports ?limit= & ?status=)
  GET    /pets/{id}       -> fetch one pet
  POST   /pets            -> create pet   (body: {"name":..,"status":..})
  PUT    /pets/{id}       -> update pet
  DELETE /pets/{id}       -> delete pet
  GET    /health          -> health check
  GET    /ping            -> simple ping
"""
import base64
import hashlib
import hmac
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = 8090

# in-memory store (id -> pet dict); guarded by a lock
_lock = threading.Lock()
_store = {
    1: {"id": 1, "name": "doggie", "status": "available"},
    2: {"id": 2, "name": "kitty", "status": "pending"},
    3: {"id": 3, "name": "birdie", "status": "sold"},
}
_next_id = 4

VALID_STATUS = {"available", "pending", "sold"}

# ---- 简单 JWT(HS256) 实现，仅教学用 ----
SECRET = b"petstore-secret"
USERS = {"admin": "admin123", "tester": "tester123"}


def _b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _jwt_token(username):
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64url(json.dumps({"sub": username, "iat": int(time.time())}).encode())
    msg = f"{header}.{payload}".encode()
    sig = _b64url(hmac.new(SECRET, msg, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def _jwt_valid(token):
    try:
        header, payload, sig = token.split(".")
        msg = f"{header}.{payload}".encode()
        expect = _b64url(hmac.new(SECRET, msg, hashlib.sha256).digest())
        return hmac.compare_digest(expect, sig)
    except (ValueError, TypeError, AttributeError):
        return False


def _auth_user(handler):
    auth = handler.headers.get("Authorization", "")
    if not auth.lower().startswith("bearer "):
        return None
    token = auth.split(" ", 1)[1].strip()
    return "user" if _jwt_valid(token) else None


def _json(body, status=200):
    data = json.dumps(body).encode("utf-8")
    return data, status, {"Content-Type": "application/json; charset=utf-8"}


def _empty(status=204):
    return b"", status, {}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # keep logs quiet

    # ---------- helpers ----------
    def _read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None  # malformed

    def _send(self, payload, status, headers):
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if payload:
            self.wfile.write(payload)

    def _route_pets_id(self, path):
        prefix = "/pets/"
        if not path.startswith(prefix):
            return None
        rest = path[len(prefix):]
        if "/" in rest or not rest.isdigit():
            return None
        return int(rest)

    def _handle(self):
        path = self.path.split("?", 1)[0]
        method = self.command

        if path in ("/health", "/ping"):
            self._send(*_json({"status": "ok", "service": "petstore-mock"}))
            return

        if path == "/auth/login" and method == "POST":
            return self._login()

        # /pets 相关路由需要 JWT 鉴权
        is_pet_route = path == "/pets" or self._route_pets_id(path) is not None
        if is_pet_route and _auth_user(self) is None:
            self._send(*_json({"error": "unauthorized", "message": "需要先登录获取 token"}, 401))
            return

        if path == "/pets":
            if method == "GET":
                return self._list_pets()
            if method == "POST":
                return self._create_pet()
            return self._method_not_allowed()

        pet_id = self._route_pets_id(path)
        if pet_id is not None:
            if method == "GET":
                return self._get_pet(pet_id)
            if method == "PUT":
                return self._update_pet(pet_id)
            if method == "DELETE":
                return self._delete_pet(pet_id)
            return self._method_not_allowed()

        self._send(*_json({"error": "not_found", "message": "No such route"}, 404))

    def _login(self):
        """POST /auth/login -> 校验用户名密码，签发 JWT。"""
        body = self._read_body()
        if body is None or not isinstance(body, dict):
            self._send(*_json({"error": "bad_request", "message": "Invalid JSON body"}, 400))
            return
        username = body.get("username")
        password = body.get("password")
        if USERS.get(username) == password:
            token = _jwt_token(username)
            self._send(*_json({"token": token, "token_type": "Bearer", "username": username}))
        else:
            self._send(*_json({"error": "invalid_credentials", "message": "用户名或密码错误"}, 401))

    # ---------- pet operations ----------
    def _list_pets(self):
        with _lock:
            pets = list(_store.values())
        status_filter = self._query("status")
        if status_filter in VALID_STATUS:
            pets = [p for p in pets if p["status"] == status_filter]
        limit = self._query("limit")
        if limit and limit.isdigit():
            pets = pets[: int(limit)]
        self._send(*_json({"total": len(pets), "items": pets}))

    def _get_pet(self, pet_id):
        with _lock:
            pet = _store.get(pet_id)
        if pet is None:
            self._send(*_json({"error": "not_found", "message": "Pet not found"}, 404))
            return
        self._send(*_json(pet))

    def _create_pet(self):
        body = self._read_body()
        if body is None:
            self._send(*_json({"error": "bad_request", "message": "Invalid JSON body"}, 400))
            return
        name = body.get("name")
        status = body.get("status", "available")
        if not name or not isinstance(name, str) or not name.strip():
            self._send(*_json({"error": "bad_request", "message": "name is required"}, 400))
            return
        if status not in VALID_STATUS:
            self._send(*_json({"error": "bad_request", "message": "status must be one of available/pending/sold"}, 400))
            return
        global _next_id
        with _lock:
            pet = {"id": _next_id, "name": name, "status": status}
            _store[_next_id] = pet
            _next_id += 1
        self._send(*_json(pet, 201))

    def _update_pet(self, pet_id):
        body = self._read_body()
        if body is None:
            self._send(*_json({"error": "bad_request", "message": "Invalid JSON body"}, 400))
            return
        with _lock:
            pet = _store.get(pet_id)
            if pet is None:
                self._send(*_json({"error": "not_found", "message": "Pet not found"}, 404))
                return
            if "name" in body:
                if not isinstance(body["name"], str) or not body["name"].strip():
                    self._send(*_json({"error": "bad_request", "message": "name invalid"}, 400))
                    return
                pet["name"] = body["name"]
            if "status" in body:
                if body["status"] not in VALID_STATUS:
                    self._send(*_json({"error": "bad_request", "message": "status invalid"}, 400))
                    return
                pet["status"] = body["status"]
        self._send(*_json(pet))

    def _delete_pet(self, pet_id):
        with _lock:
            existed = _store.pop(pet_id, None) is not None
        if not existed:
            self._send(*_json({"error": "not_found", "message": "Pet not found"}, 404))
            return
        self._send(*_empty(204))

    # ---------- misc ----------
    def _query(self, key):
        if "?" not in self.path:
            return None
        qs = self.path.split("?", 1)[1]
        for part in qs.split("&"):
            if "=" in part:
                k, v = part.split("=", 1)
                if k == key:
                    return v
        return None

    def _method_not_allowed(self):
        self._send(*_json({"error": "method_not_allowed"}, 405))

    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()

    def do_PUT(self):
        self._handle()

    def do_DELETE(self):
        self._handle()


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Petstore mock API 靶场 listening on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

