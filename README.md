# Red Team Lab

> A small, self-contained, intentionally-vulnerable network you attack **from the inside** — built to practice reconnaissance, exploitation, lateral movement and pivoting end-to-end, entirely on your own machine.

![status](https://img.shields.io/badge/status-active-success)
![docker](https://img.shields.io/badge/runs%20on-Docker%20%7C%20Podman-2496ED?logo=docker&logoColor=white)
![python](https://img.shields.io/badge/built%20with-Python%20%7C%20Flask-3776AB?logo=python&logoColor=white)
![license](https://img.shields.io/badge/license-MIT-blue)
![purpose](https://img.shields.io/badge/purpose-education%20%2F%20authorized%20only-orange)

---

## ⚠️ Legal & ethical use

This project ships software that is **deliberately insecure**. It exists so you
can learn offensive security **against targets you own**.

- Run it only on your own machine, in the isolated Docker/Podman networks it
  creates. **Never expose these containers to a hostile network or the public
  internet** — they are vulnerable by design.
- The credentials, "secrets" and flags inside are **fictional props** for the
  exercise. They are not real accounts.
- Do **not** point any technique you practice here at a system you do not own or
  do not have **explicit written authorization** to test. Unauthorized access to
  computer systems is a crime in most jurisdictions.

You are responsible for how you use this knowledge.

---

## Why this lab exists

Most beginner material teaches one bug at a time: a single SQL injection, a
single default password. Real engagements are **chains** — a low-severity info
leak feeds a crack, which gives a foothold, which lets you pivot into a segment
you couldn't even see before, which hands you the keys to the next box.

This lab is built around that idea. It is a **multi-stage kill chain across a
segmented network**:

- an untrusted **DMZ** you start in, and
- an **internal segment** that is genuinely unreachable until you compromise the
  gateway and pivot through it.

Every device models a **realistic, named vulnerability class** rather than a toy
puzzle, so the muscle memory transfers to real assessments and to CTF /
certification prep (OSCP-style, TryHackMe, HTB).

### What you practice

| Phase | Skills exercised |
|-------|------------------|
| Recon | host discovery, service/version scanning, banner analysis |
| Initial access | unauthenticated config leak, offline hash cracking, authenticated RCE |
| Exploitation | OS command injection, IDOR, path traversal, default credentials |
| Lateral movement | pivoting through a dual-homed host into a non-routed segment |
| Post-exploitation | credential looting, trust relationships, chaining loot box-to-box |
| Protocols | HTTP admin panels, SMB, RTSP video streaming |

---

## Architecture

Two Docker networks. You land in the **DMZ** (`10.10.10.0/24`). The **internal**
segment (`10.20.20.0/24`) is created with `internal: true`, so Docker gives it
**no route out** — you cannot reach it from your foothold until you own the
router that bridges both.

```mermaid
flowchart LR
    subgraph DMZ["DMZ  ·  10.10.10.0/24  (your foothold)"]
        ATT["attacker  .100<br/>nmap · curl · smbclient<br/>john/crack · sshpass · proxychains"]
        NAS["nas  .5<br/>anonymous SMB share"]
        PC1["pc1  .10<br/>DVWA web app"]
        CAM["cam1  .20<br/>IP-cam panel<br/>(default creds)"]
        RT["router  .2<br/>dual-homed gateway"]
    end

    subgraph INT["internal  ·  10.20.20.0/24  (internal: true — NOT routed)"]
        RT2["router  .254<br/>(eth1)"]
        PH["phone  .50<br/>companion API"]
        RC["rtspcam  .60<br/>NVR admin + RTSP"]
    end

    ATT --> NAS & PC1 & CAM
    ATT -->|"attacks"| RT
    RT === RT2
    RT2 -. "pivot only" .-> PH
    RT2 -. "pivot only" .-> RC
```

### Devices

| Host | IP | Segment | Service | Vulnerability class |
|------|-----|---------|---------|---------------------|
| **attacker** | `10.10.10.100` | DMZ | Alpine toolbox | *(your box)* |
| **router** | `10.10.10.2` / `10.20.20.254` | DMZ + internal | Flask admin UI | unauth config leak → crack → **command injection (RCE)** |
| **nas** | `10.10.10.5` | DMZ | Samba | anonymous share with planted secrets |
| **pc1** | `10.10.10.10` | DMZ | DVWA | SQLi / XSS / command injection / brute force |
| **cam1** | `10.10.10.20` | DMZ | busybox httpd | factory-**default credentials** |
| **phone** | `10.20.20.50` | internal | Flask API | **IDOR** + **path traversal** |
| **rtspcam** | `10.20.20.60` | internal | Flask + mediamtx | authenticated **command injection (RCE)** + open RTSP |

---

## The intended kill chain

The "hard path" is a single connected chain: each stage produces the exact loot
the next stage needs.

```mermaid
flowchart TD
    A["① RECON<br/>scan the DMZ"] --> B["② ROUTER: GET /backup.cfg<br/>(no auth) leaks admin md5crypt hash"]
    B --> C["crack the hash offline<br/>admin : ********"]
    C --> D["③ log in → /admin/ping<br/>OS command injection → <b>root RCE</b>"]
    D --> E["④ PIVOT<br/>router is dual-homed →<br/>reach 10.20.20.0/24"]
    E --> F["⑤ PHONE API<br/>IDOR (X-User-Id header) +<br/>path traversal → steal credentials.txt"]
    F --> G["⑥ CAMERA<br/>log in with looted operator creds"]
    G --> H["⑦ firmware 'update URL' → shell<br/>command injection → <b>root RCE</b>"]
    H --> I["🚩 /root/flag.txt"]
```

1. **Recon.** From the attacker box, sweep the DMZ (`nmap -sn`, then
   `-sV`). Four live hosts answer; the internal segment is invisible.
2. **Router config leak.** `GET /backup.cfg` needs no authentication and exports
   the full config — including the admin password **hash** and a hint that the
   router has a second interface on a hidden network.
3. **Crack & log in.** The hash is `md5crypt` (`$1$`). Crack it against a
   wordlist, then log into the admin UI. The "Network Diagnostics → ping" field
   concatenates your input straight into a shell → **OS command injection → RCE
   as root** on the router.
4. **Pivot.** The router is **dual-homed** (`eth0` in the DMZ, `eth1` in the
   internal segment). Now that you own it, you can reach `10.20.20.0/24` — a
   segment that was genuinely unroutable a minute ago.
5. **Phone.** The internal companion API trusts a client-supplied `X-User-Id`
   header (**IDOR** → become the device owner), and its download endpoint joins
   your input into a path with no checks (**path traversal**). Between them you
   read the owner's `credentials.txt` — which holds the **camera operator login**.
6. **Camera.** Log into the NVR web admin with the looted creds. The real RTSP
   stream (`rtsp://10.20.20.60:8554/cam/ch01`) is also exposed with no auth.
7. **Camera RCE → flag.** "Check for firmware update" passes your URL to `curl`
   in a shell → **command injection → root RCE** → read `/root/flag.txt`.

### Flags

```
FLAG{idor_plus_traversal_owns_the_phone}
FLAG{rtsp_cam_pwned_with_looted_operator_creds}
```

---

## Tech stack

- **Containerization:** Docker Compose (primary) / rootless **Podman** (alt), two
  bridge networks with one marked `internal: true` for true segmentation.
- **Vulnerable services:** **Python 3 + Flask** (router, phone, camera NVR),
  **busybox httpd** (IP-cam panel), **Samba** (`dperson/samba`), **DVWA**.
- **Real RTSP video:** **mediamtx** + **ffmpeg** publishing a live test pattern,
  so the camera streams genuine RTSP rather than faking it.
- **Attacker toolbox:** Alpine + `nmap`, `smbclient`, `curl`, `proxychains-ng`,
  `sshpass`, `john`, and a tiny pure-Python `crack` (a wordlist cracker for Unix
  `crypt` hashes that runs on **any CPU**, including ones without AVX2 where the
  SIMD builds of john/hashcat refuse to start).

---

## Quick start

### Docker Compose (recommended)

```bash
git clone https://github.com/voidsecurity404/red-team-lab.git
cd red-team-lab
docker compose up -d --build        # build images + start the whole network
docker compose ps                   # confirm 7 containers are up
docker exec -it lab-attacker bash   # drop into the attacker box — hack from here
```

Tear down with `docker compose down`.

### Podman (rootless, no daemon)

A standalone control script mirrors the same topology using rootless Podman —
handy on a Linux host where you'd rather not run a Docker daemon:

```bash
./lab.sh up        # build images, create both networks, start every device
./lab.sh status    # show what's running and each device's IP
./lab.sh attack    # shell into the attacker box
./lab.sh down      # stop and remove everything
./lab.sh rebuild   # down, then up
```

### First moves (inside the attacker box)

```bash
nmap -sn 10.10.10.0/24                              # who's alive
nmap -sV -p- 10.10.10.2 10.10.10.5 10.10.10.10 10.10.10.20
smbclient -N //10.10.10.5/Public                    # anonymous file access
curl -u admin:admin http://10.10.10.20/             # default-cred camera
curl -s http://10.10.10.2/backup.cfg                # the router config leak
# DVWA at http://10.10.10.10 (admin/password, run "Setup" first)
```

> **Spoiler-free by design.** The chain above is the *intended* path, stated at a
> high level. The actual payloads — how you shape the injection, which header to
> forge, which traversal sequence reads the right file — are left for you to
> discover. That discovery is the whole point.

---

## Repository layout

```
devices/
  attacker/   Alpine + offensive tooling + crack.py (pure-Python hash cracker)
  router/     Flask dual-homed gateway — backup leak → crack → command injection
  phone/      Flask internal API — IDOR + path traversal
  rtspcam/    Flask NVR admin + real RTSP (mediamtx + ffmpeg) — authenticated RCE
  camera/     busybox httpd IP-cam panel — HTTP Basic auth, factory defaults
  nas/share/  files exposed over anonymous SMB (the planted "secrets")
docker-compose.yml   the network (primary)
lab.sh               rootless-Podman version (alternative, Linux host)
```

---

## Extending the lab

Ideas on the roadmap — PRs and forks welcome:

- [ ] a second web app (OWASP Juice Shop) on a new workstation
- [ ] a crown-jewel database deeper inside the internal segment
- [ ] an Active Directory / SMB box for Windows-style lateral movement
- [ ] a reverse-proxy / WAF layer in front of the DMZ web apps
- [ ] guided + spoiler walkthrough in `/docs`

---

## License

[MIT](LICENSE) — do whatever you like with the lab itself. The responsibility for
how you apply the skills it teaches is entirely yours; see **Legal & ethical use**
above.
