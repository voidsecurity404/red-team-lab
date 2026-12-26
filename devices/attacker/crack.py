#!/usr/bin/env python3
"""
crack — a tiny wordlist cracker for Unix crypt hashes ($1$ md5crypt,
$5$/$6$ sha-crypt, etc). Pure Python, so it runs on any CPU — unlike the
SIMD builds of john/hashcat, which need AVX2 this lab host does not have.

usage:  crack <hashfile> <wordlist>
        hashfile lines may be  user:hash  or just  hash
"""
import sys, crypt

def saltspec(h):
    if h.startswith("$"):
        p = h.split("$")            # ['', id, salt, digest]
        if len(p) >= 4:
            return "$" + p[1] + "$" + p[2] + "$"
    return h[:2]                     # legacy DES

def main():
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(1)
    hashfile, wordlist = sys.argv[1], sys.argv[2]
    targets = []
    with open(hashfile, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            user, h = line.split(":", 1) if ":" in line else ("", line)
            targets.append((user, h))
    with open(wordlist, encoding="utf-8", errors="ignore") as f:
        words = [w.rstrip("\n") for w in f]
    for user, h in targets:
        ss = saltspec(h)
        hit = None
        for w in words:
            try:
                if crypt.crypt(w, ss) == h:
                    hit = w
                    break
            except Exception:
                pass
        label = user or "(hash)"
        print(f"{label:>12} : {hit if hit is not None else '<not found>'}")

if __name__ == "__main__":
    main()
