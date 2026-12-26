#!/usr/bin/env python3
"""
HomeGate R2 — router admin web UI (intentionally vulnerable, lab only).

Attack chain (hard):
  1. GET /backup.cfg          -> no auth; leaks the admin password HASH
  2. crack the md5crypt hash  -> recovers the plaintext admin password
  3. POST /  (login)          -> authenticated session
  4. POST /admin/ping host=.. -> OS command injection -> RCE on the router
  5. router is dual-homed      -> pivot into 10.20.20.0/24
"""
import os
from flask import Flask, request, make_response, redirect

app = Flask(__name__)

# admin / chocolate  (md5crypt hash is what leaks in the backup)
ADMIN_USER = "admin"
ADMIN_HASH = "$1$R0ut3r$4QwMDRJNhpI0FmMLt1jMl1"
SESSION = "s3ssion_" + os.urandom(6).hex()

PAGE = """<!doctype html><html><head><title>HomeGate R2</title>
<style>body{{font-family:Arial;background:#101418;color:#dce3ea;margin:0}}
header{{background:#334155;padding:12px 18px;font-weight:bold}}
.w{{max-width:760px;margin:24px auto;padding:0 16px}}
.c{{background:#1b212a;border:1px solid #2b333d;border-radius:8px;padding:16px;margin-bottom:16px}}
input{{padding:7px;border-radius:5px;border:1px solid #444;background:#0d1116;color:#dce3ea}}
button{{padding:7px 14px;border:0;border-radius:5px;background:#0ea5e9;color:#fff;cursor:pointer}}
pre{{background:#0d1116;padding:10px;border-radius:6px;overflow:auto}}</style></head>
<body><header>HomeGate R2 &nbsp;·&nbsp; Firmware 2.0.7 &nbsp;·&nbsp; Gateway 10.10.10.2</header>
<div class="w">{body}</div></body></html>"""


def logged_in():
    return request.cookies.get("session") == SESSION


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        import crypt
        u = request.form.get("user", "")
        p = request.form.get("password", "")
        if u == ADMIN_USER and crypt.crypt(p, ADMIN_HASH) == ADMIN_HASH:
            r = make_response(redirect("/admin"))
            r.set_cookie("session", SESSION)
            return r
        body = "<div class='c'><b style='color:#f87171'>Login failed.</b></div>" + login_form()
        return PAGE.format(body=body)
    if logged_in():
        return redirect("/admin")
    return PAGE.format(body=login_form())


def login_form():
    return ("<div class='c'><h3>Administrator login</h3>"
            "<form method='post'>"
            "<p>User: <input name='user'></p>"
            "<p>Password: <input name='password' type='password'></p>"
            "<button>Sign in</button></form>"
            "<p style='color:#64748b'>Config backup: <a style='color:#38bdf8' href='/backup.cfg'>/backup.cfg</a></p></div>")


@app.route("/backup.cfg")
def backup():
    # Classic router flaw: config export reachable with no authentication.
    cfg = f"""# HomeGate R2 configuration export
[system]
hostname = router
firmware = 2.0.7
lan_ip   = 10.10.10.2
wan_ip   = 10.10.10.2

[admin]
username = {ADMIN_USER}
password = {ADMIN_HASH}

[interfaces]
eth0 = 10.10.10.2/24      ; guest / DMZ segment
eth1 = 10.20.20.254/24    ; INTERNAL segment (iot, phones)

[dhcp.internal]
range = 10.20.20.50-10.20.20.99
note  = internal devices are not routed to the DMZ
"""
    resp = make_response(cfg)
    resp.headers["Content-Type"] = "text/plain"
    return resp


@app.route("/admin")
def admin():
    if not logged_in():
        return redirect("/")
    body = """<div class='c'><h3>Dashboard</h3>
      <p>WAN: up &nbsp; LAN: up &nbsp; Internal (eth1): up</p></div>
      <div class='c'><h3>Network Diagnostics</h3>
      <form method='post' action='/admin/ping'>
        <p>Ping host: <input name='host' value='10.20.20.254'> <button>Run</button></p>
      </form><p style='color:#64748b'>Runs the system ping utility.</p></div>"""
    return PAGE.format(body=body)


@app.route("/admin/ping", methods=["POST"])
def ping():
    if not logged_in():
        return redirect("/")
    host = request.form.get("host", "")
    # VULNERABLE: unsanitised input passed straight to the shell.
    out = os.popen("ping -c 1 -W 1 " + host).read()
    body = (f"<div class='c'><h3>Diagnostics output</h3><pre>{out}</pre>"
            "<p><a style='color:#38bdf8' href='/admin'>&larr; back</a></p></div>")
    return PAGE.format(body=body)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
