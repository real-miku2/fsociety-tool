# Fsociety Tool

A terminal-styled, arrow-key-driven security toolkit in a single Python file. Red Matrix boot, HUD panel layout, 45+ tools across network probing, OSINT, and offline utilities.

## What it is

A GUI-in-a-terminal built on pygame. Boots with an animated Matrix rain and a HUD with two scrolling tool panels plus a utilities menu. Everything runs locally — no telemetry, no account, no cloud sync.

**Use it against infrastructure you own or have written authorization to test.** Some of these tools will get you flagged or banned from networks you do not control.

## Install

### Prerequisites

- Python 3.9 or newer
- A graphical display (pygame needs a window — SSH sessions need X11 forwarding or VNC)
- Optional, on Linux: `aircrack-ng` and/or `hashcat` for Brute WiFi
- Optional: `traceroute` (Linux) / built-in `tracert` (Windows) for Traceroute

### Linux / macOS

```bash
git clone https://github.com/<your-username>/fsociety-tool.git
cd fsociety-tool
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 fsociety_tool.py
```

Or, using the launcher:

```bash
chmod +x run.sh
./run.sh
```

### Windows

```powershell
git clone https://github.com/<your-username>/fsociety-tool.git
cd fsociety-tool
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python fsociety_tool.py
```

Or double-click `run.bat`.

## First run

1. Animated boot (~3 seconds, ENTER to skip)
2. **Login gate** — asks for username and email once, saves to `user.json` next to the script
3. HUD appears

The login gate is local only. It does not authenticate against any server. Delete `user.json` to clear it.

## Configuration

### `api.json`

Auto-created on first save. Edit through **Settings → API Keys**, or place your keys directly:

```json
{
  "virustotal": "",
  "abuseipdb": "",
  "urlscan": "",
  "numverify": "",
  "abstract_email": "",
  "hibp_api_key": ""
}
```

Tools that need a key will print a friendly hint if it's missing instead of crashing. OSINT tools that work without a key: **Domain / DNS / Web Infra**, **People / Username / Social**, **Discord Lookup by ID**, **HTTP Security Headers**, **RDAP Domain Lookup**, **SPF / DMARC Audit**, **DNSSEC Check**, **TLS Certificate Inspector**, **Certificate Transparency**, **Public IP Lookup**.

### `user.json`

Created by the first-run login:

```json
{"username": "you", "email": "you@example.com"}
```

Delete the file to be prompted again on next launch.

### `assets/face.png`

Optional. If present, the boot screen draws it under the title with a red tint and a bordered frame. Any PNG, JPG, or GIF works — auto-scaled to 240px wide. Delete or rename to return to text-only boot.

## Tool inventory

### Network panel

| Tool | What it does | Needs |
|---|---|---|
| Network Scan | Probes a subnet on 22/80/443/445/3389 | — |
| Device Discovery | ARP table, mDNS query, SSDP M-SEARCH | — |
| Traffic Analysis | 8-second scapy capture, protocol counts, top talkers | scapy, root on Linux |
| Stress Testing | 8-second HTTP load probe with req/s + error count | — |
| Netcat / Socat | Raw TCP connect + GET probe, dumps 40 lines | — |
| Brute WiFi | WPA capture attack via aircrack-ng or hashcat | aircrack-ng or hashcat, a `.cap` file |
| Vuln Scanners | 100-thread port sweep, banner grab | — |
| Local Network Info | Hostname, addresses, outbound IPv4 | — |
| TCP Latency Probe | One TCP handshake, measured | — |
| Traceroute | 12-hop route trace | traceroute (Linux) / tracert (Windows) |
| Gateway Discovery | Default gateway, no scan | — |
| DDoS Attack | 200-thread TCP load generator, 15s, live rps | — |
| Public IP Lookup | Egress IP + ISP/ASN/country | — |
| DNS Record Lookup | A/AAAA/MX/NS/TXT | dnspython |
| HTTP Reachability | Status, redirect, content type, response time | — |
| TCP Port Check | Open/closed/refused/timeout for one port | — |

### OSINT panel

| Tool | What it does | Needs |
|---|---|---|
| Domain / DNS / Web Infra | A + DNS records + HTTP HEAD, server banner | dnspython (full records) |
| People / Username / Social | Checks 16 platforms for a handle | — |
| Discord Lookup by ID | Snowflake → account creation timestamp | — |
| Creds & Breaches | HIBP lookup + gravatar hash | `hibp_api_key` |
| VirusTotal | URL/domain/IP/hash reputation | `virustotal` |
| Abstract Email | Email validation & risk score | `abstract_email` |
| AbuseIPDB | IP abuse reports | `abuseipdb` |
| URLScan | Submit URL for public scan | optional `urlscan` |
| NumVerify | Phone number validation | `numverify` |
| HTTP Security Headers | HSTS / CSP / X-Frame-Options audit | — |
| RDAP Domain Lookup | Registration dates, nameservers, status | — |
| SPF / DMARC Audit | Anti-spoofing DNS records | dnspython |
| DNSSEC Check | DNSKEY + DS records | dnspython |
| TLS Certificate Inspector | Subject, issuer, validity, SANs, cipher | — |
| Certificate Transparency | crt.sh subdomain search | — |

### Utilities panel

Base64 / Base32 / hex / URL encode + decode · MD5 · SHA256 · ROT13 · reverse · password strength · char/word/line count. All offline.

## Controls

| Key | Action |
|---|---|
| UP / DOWN | Move selection |
| TAB | Switch panel (Network → OSINT → Utilities) |
| ENTER | Select / run / save |
| ESC | Back / quit |
| F | Settings |
| Q | Quit (from HUD) |

## Settings

- **Theme** — default (red), blue, green, yellow, rainbow (animated)
- **Language** — English, Italiano, Русский, Polski, Español, Français
- **API Keys** — enter and save the six keys above (stored in `api.json`)
- **Credits** — real-miku2

## Troubleshooting

**"No module named pygame"** — `pip install -r requirements.txt`. Make sure venv is activated.

**"No available video device"** — pygame can't find a display. On a headless server, forward X11 (`ssh -X`) or use VNC.

**Traffic Analysis fails with PermissionError** — packet capture needs root on Linux (`sudo python3 fsociety_tool.py`) or Administrator on Windows.

**Brute WiFi says "neither aircrack-ng nor hashcat found"** — `sudo apt install aircrack-ng` or `sudo apt install hashcat`.

**DNS tools say "dnspython not installed"** — `pip install dnspython`.

**Login gate is asking again** — `user.json` was deleted, or you're running from a different working directory. The file lives next to the script.

**Boot screen has no face image** — place a PNG at `assets/face.png`.

## Warning

Several tools here are shaped like attack tools even when you point them at your own equipment:

- **Vuln Scanners** sweeps 60,000 ports by default. Never aim it at a host you don't own.
- **Stress Testing** and **DDoS Attack** generate real TCP load. Use only against your own endpoints.
- **Brute WiFi** requires a capture file you generated against a network you control. Do not use it against networks you do not administrate.

If you push this repo publicly, expect a GitHub security review to flag those four tools.

## License

MIT — see `LICENSE`.

## Credits

Fsociety Tool · *we are fsociety*
