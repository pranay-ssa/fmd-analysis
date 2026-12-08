"""Classify a candidate MLflow tracking URI in one command. Standard library only.

    python mlflow_preflight.py https://host[/path] [--experiment FMD_Model_Development] [--tag program:FMD]

Reads MLFLOW_TRACKING_TOKEN, or MLFLOW_TRACKING_USERNAME and MLFLOW_TRACKING_PASSWORD, when set.
Exit code 0 means the URL answered as a usable MLflow tracking server.

Answers the only question that matters before writing client code: is this URL MLflow, and if not,
what is it? Written because a vendor console, a dead replica and a live tracking server all look
like "the link is broken" from the client side.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CONNECT_TIMEOUT = 10
READ_TIMEOUT = 20


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Surface 3xx instead of silently landing on a login page."""

    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def auth_headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    token = os.getenv("MLFLOW_TRACKING_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
        return headers
    user = os.getenv("MLFLOW_TRACKING_USERNAME")
    password = os.getenv("MLFLOW_TRACKING_PASSWORD")
    if user and password:
        raw = base64.b64encode(f"{user}:{password}".encode()).decode()
        headers["Authorization"] = f"Basic {raw}"
    return headers


def post(url: str, payload: dict, timeout: int = READ_TIMEOUT):
    """Return (status, headers, body) or (None, {'error': ...}, '')."""
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=auth_headers(), method="POST")
    try:
        with _opener.open(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except urllib.error.URLError as e:
        return None, {"error": str(e.reason)}, ""
    except (TimeoutError, socket.timeout):
        return None, {"error": "timed out"}, ""


def get(url: str, timeout: int = READ_TIMEOUT):
    req = urllib.request.Request(url, headers=auth_headers(), method="GET")
    try:
        with _opener.open(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except urllib.error.URLError as e:
        return None, {"error": str(e.reason)}, ""
    except (TimeoutError, socket.timeout):
        return None, {"error": "timed out"}, ""


def check_network(host: str, port: int) -> dict:
    out = {"host": host, "port": port}
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        out["dns"] = sorted({i[4][0] for i in infos})
    except socket.gaierror as e:
        out["dns_error"] = str(e)
        return out

    t0 = time.time()
    try:
        raw = socket.create_connection((host, port), timeout=CONNECT_TIMEOUT)
        out["tcp_ok"] = True
        out["tcp_ms"] = int((time.time() - t0) * 1000)
    except OSError as e:
        out["tcp_error"] = str(e)
        return out

    if port == 443:
        ctx = ssl.create_default_context()
        try:
            with ctx.wrap_socket(raw, server_hostname=host) as s:
                out["tls_ok"] = True
                cert = s.getpeercert()
                out["tls_expires"] = cert.get("notAfter")
        except ssl.SSLError as e:
            out["tls_error"] = str(e)
    raw.close()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("uri", help="candidate tracking URI")
    ap.add_argument("--experiment", default=None, help="experiment name expected to exist")
    ap.add_argument("--tag", default=None, help="run tag filter, e.g. program:FMD")
    args = ap.parse_args()

    parsed = urllib.parse.urlparse(args.uri)
    host = parsed.hostname or ""
    scheme = parsed.scheme or "https"
    port = parsed.port or (443 if scheme == "https" else 80)
    base = args.uri.rstrip("/")

    if not host:
        print(f"VERDICT: not a URL: {args.uri!r}")
        return 2

    print(f"target        {base}")
    net = check_network(host, port)
    print(f"dns           {net.get('dns') or net.get('dns_error')}")
    if "tcp_ok" not in net:
        print(f"tcp           failed: {net.get('tcp_error')}")
        print("VERDICT: unreachable (name does not resolve, or the port is closed)")
        return 1
    print(f"tcp           ok in {net.get('tcp_ms')} ms")
    if port == 443:
        print(f"tls           {'ok, cert to ' + str(net.get('tls_expires')) if net.get('tls_ok') else 'failed: ' + str(net.get('tls_error'))}")

    status, headers, body = get(base + "/")
    if status is None:
        print(f"http GET /    no response: {headers.get('error')}")
        if net.get("tls_ok"):
            print("VERDICT: front door is up but nothing behind it is answering. Not an auth problem.")
        return 1
    loc = headers.get("Location") or headers.get("location")
    print(f"http GET /    {status}" + (f" -> {loc[:120]}" if loc else ""))
    if "login.microsoftonline" in str(loc):
        print("note          Entra sign-in redirect: the app is behind Entra ID, not anonymous")

    status, headers, body = post(base + "/api/2.0/mlflow/experiments/search", {"max_results": 5})
    if status == 404:
        # older servers expose only the list endpoint
        status, headers, body = post(base + "/api/2.0/mlflow/experiments/list", {})
    www = headers.get("WWW-Authenticate") or headers.get("www-authenticate") or ""
    snippet = body.replace("\n", " ")[:160]

    if status is None:
        print(f"mlflow api    no response: {headers.get('error')}")
        print("VERDICT: no HTTP answer on the MLflow REST path")
        return 1

    print(f"mlflow api    {status} {snippet}")

    if status in (301, 302, 303, 307, 308):
        loc = str(headers.get("Location") or headers.get("location") or "")
        print(f"redirect      {loc[:120]}")
        if "login" in loc.lower():
            print("VERDICT: auth wall. MLflow basic-auth is enabled on this server, so a username and")
            print("         password are required: MLFLOW_TRACKING_USERNAME and MLFLOW_TRACKING_PASSWORD,")
            print("         created by their admin. An Entra token will not work here.")
            return 1
        print("VERDICT: the MLflow path redirects elsewhere, likely a proxy or a UI route")
        return 1

    if status >= 500:
        print("VERDICT: server error. The app is up and answering, but this MLflow endpoint fails.")
        print("         Report the status and path; nothing on the client side causes this.")
        return 1

    if status == 200 and "experiments" in body:
        try:
            names = [e.get("name") for e in json.loads(body).get("experiments", [])]
            print(f"experiments   {names[:10]}")
        except json.JSONDecodeError:
            print("experiments   response is not JSON, which is odd for a 200")
        verdict = "tracking server, reachable and authorizing this client"
        code = 0
    elif status in (401, 403):
        kind = "bearer token" if "bearer" in www.lower() else ("basic auth" if "basic" in www.lower() else "unknown scheme")
        print(f"auth          required, suggests {kind}")
        verdict = "tracking server, auth required. Supply MLFLOW_TRACKING_TOKEN or username/password"
        code = 0
    elif status == 400 and "error_code" in body:
        print("note          server answered with MLflow's own error envelope")
        verdict = "tracking server, but it rejected the probe parameters. Check server version"
        code = 0
    elif status == 404:
        print("VERDICT: NOT a tracking server. 404 on the MLflow REST path means this host serves "
              "something else (console, dashboard, API gateway). Ask for the MLflow URI itself.")
        return 1
    else:
        print(f"VERDICT: unexpected status {status} on the MLflow REST path")
        return 1

    srv = str(headers.get("Server") or headers.get("server") or "")
    gen = "3.x" if "uvicorn" in srv.lower() else ("2.x" if "mlflow" in srv.lower() else "unknown")
    print(f"generation    MLflow {gen} (server header: {srv or 'none'})")
    if gen == "2.x":
        print("note          a 3.x client cannot log models here: log_model posts to /logged-models,")
        print("              which 2.x does not serve (404). Pin the client to the server's major.")

    if args.experiment:
        qs = urllib.parse.urlencode({"experiment_name": args.experiment})
        st, _, bd = get(f"{base}/api/2.0/mlflow/experiments/get-by-name?{qs}")
        if st == 200:
            exp = json.loads(bd)["experiment"]
            print(f"experiment    {args.experiment} exists, id={exp.get('experiment_id')}")
            if args.tag:
                key, _, val = args.tag.partition(":")
                st2, _, bd2 = post(base + "/api/2.0/mlflow/runs/search",
                                   {"experiment_ids": [exp["experiment_id"]], "max_results": 5,
                                    "filter": f"tags.`{key}` = '{val}'"})
                if st2 == 200:
                    runs = json.loads(bd2).get("runs", [])
                    print(f"runs tagged   {args.tag}: {len(runs)} found")
        elif st == 404:
            print(f"experiment    {args.experiment} does not exist yet, it will be created on first log")
        else:
            print(f"experiment    lookup returned {st}")

    print(f"VERDICT: {verdict}")
    return code


if __name__ == "__main__":
    sys.exit(main())
