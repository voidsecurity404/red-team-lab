#!/usr/bin/env python3
"""
VisionCam NVR web admin (intentionally vulnerable, lab only).

Attack chain (hard), internal network, after the phone loot:
  1. log in with the creds stolen from the phone: operator / S3curCam!2024
  2. Maintenance > "Check for firmware update" fetches a URL via curl
     -> OS command injection -> RCE -> read /root/flag.txt
Also: the RTSP stream rtsp://10.20.20.60:8554/cam/ch01 is exposed with no auth.
"""
import os
from flask import Flask, request, make_response, redirect

app = Flask(__name__)

USER, PASSWD = "operator", "S3curCam!2024"
SESSION = "cam_" + os.urandom(6).hex()

PAGE = """<!doctype html><html><head><title>VisionCam NVR</title>
<style>body{{font-family:Arial;background:#0c0f13;color:#d7dde3;margin:0}}
header{{background:#7c2d12;padding:12px 18px;font-weight:bold;color:#fff}}
.w{{max-width:760px;margin:24px auto;padding:0 16px}}
.c{{background:#161b22;border:1px solid #27303a;border-radius:8px;padding:16px;margin-bottom:16px}}
input{{padding:7px;border-radius:5px;border:1px solid #444;background:#0d1116;color:#dce3ea;width:60%}}
button{{padding:7px 14px;border:0;border-radius:5px;background:#f97316;color:#fff;cursor:pointer}}
pre{{background:#0d1116;padding:10px;border-radius:6px;overflow:auto}}</style></head>
<body><header>VisionCam NVR &nbsp;·&nbsp; Firmware 3.1.0 &nbsp;·&nbsp; 10.20.20.60</header>
<div class="w">{body}</div></body></html>"""


def logged_in():
    return request.cookies.get("session") == SESSION


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if request.form.get("user") == USER and request.form.get("password") == PASSWD:
            r = make_response(redirect("/admin"))
            r.set_cookie("session", SESSION)
            return r
        return PAGE.format(body="<div class='c' style='color:#f87171'>Access denied.</div>" + form())
    return redirect("/admin") if logged_in() else PAGE.format(body=form())


def form():
    return ("<div class='c'><h3>Operator login</h3><form method='post'>"
            "<p>User: <input name='user'></p>"
            "<p>Password: <input name='password' type='password'></p>"
            "<button>Sign in</button></form></div>")


@app.route("/admin")
def admin():
    if not logged_in():
        return redirect("/")
    body = """<div class='c'><h3>Live stream</h3>
      <p>RTSP: <code style="color:#7ee787">rtsp://10.20.20.60:8554/cam/ch01</code> (no authentication)</p></div>
      <div class='c'><h3>Maintenance</h3>
      <form method='post' action='/admin/fwcheck'>
      <p>Firmware update server URL:</p>
      <p><input name='url' value='http://updates.visioncam.local/latest'> <button>Check for update</button></p>
      </form><p style='color:#64748b'>Fetches the version manifest from the given URL.</p></div>"""
    return PAGE.format(body=body)


@app.route("/admin/fwcheck", methods=["POST"])
def fwcheck():
    if not logged_in():
        return redirect("/")
    url = request.form.get("url", "")
    # VULNERABLE: URL concatenated into a shell command.
    out = os.popen("curl -s --max-time 3 " + url + " 2>&1").read()
    body = (f"<div class='c'><h3>Update check</h3><pre>{out or '(no output)'}</pre>"
            "<p><a style='color:#fb923c' href='/admin'>&larr; back</a></p></div>")
    return PAGE.format(body=body)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
