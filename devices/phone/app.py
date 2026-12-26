#!/usr/bin/env python3
"""
Nexus-X Companion API (intentionally vulnerable, lab only).
A phone backup/companion service left exposed on the internal network.

Attack chain (hard), reachable only after pivoting through the router:
  1. GET /                         -> banner, hints at the API
  2. GET /api/v1/files             -> trusts the X-User-Id header (default 1001 = guest)
                                      IDOR: set X-User-Id: 1000 to list the owner's files
  3. GET /api/v1/download?user=&file=  -> path traversal (no sanitisation)
                                      read 1000's secret, or ../../etc/passwd
"""
import os
from flask import Flask, request, jsonify, Response

app = Flask(__name__)
BASE = "/data"

BANNER = {
    "service": "Nexus-X Companion API",
    "version": "2.1",
    "device": "Nexus-X (Android 11)",
    "endpoints": ["/api/v1/files", "/api/v1/download?user=<id>&file=<name>"],
    "note": "debug build - authentication handled by the app, header X-User-Id",
}


@app.route("/")
def index():
    return jsonify(BANNER)


@app.route("/api/v1/files")
def files():
    # VULNERABLE: identity taken from a client-supplied header -> IDOR.
    uid = request.headers.get("X-User-Id", "1001")
    d = os.path.join(BASE, uid)
    if not os.path.isdir(d):
        return jsonify({"error": "unknown user", "user": uid}), 404
    return jsonify({"user": uid, "files": sorted(os.listdir(d))})


@app.route("/api/v1/download")
def download():
    # VULNERABLE: user + file concatenated into a path with no checks -> traversal.
    user = request.args.get("user", "1001")
    fname = request.args.get("file", "")
    path = os.path.join(BASE, user, fname)
    try:
        with open(path, "rb") as f:
            data = f.read()
        return Response(data, mimetype="text/plain")
    except Exception as e:
        return jsonify({"error": str(e), "path": path}), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
