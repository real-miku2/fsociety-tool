#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fsociety Tool
Run: python3 fsociety_tool.py
Deps: pip install pygame dnspython (optional: scapy)
Keys: arrows move, Tab switch panel, Enter select/run, ESC back/quit

Optional assets:
  assets/face.png   — portrait drawn under boot title (red-tinted)
  api.json          — API keys (auto-created on first save)
  user.json         — stored username/email (first-run login gate)
"""
import os, sys, re, time, random, json, string, base64, hashlib, urllib.parse, colorsys
import socket, threading, subprocess, ssl, urllib.request, urllib.error, shutil
from queue import Queue
import pygame

# ---------- module paths + persisted state ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API_FILE = os.path.join(BASE_DIR, "api.json")
USER_FILE = os.path.join(BASE_DIR, "user.json")
FACE_FILE = os.path.join(BASE_DIR, "assets", "face.png")

API_DEFAULT = {
    "virustotal": "",
    "abuseipdb": "",
    "urlscan": "",
    "numverify": "",
    "abstract_email": "",
    "hibp_api_key": "",
}
API_FIELDS = [
    ("virustotal", "VirusTotal API key"),
    ("abuseipdb", "AbuseIPDB API key"),
    ("urlscan", "URLScan API key"),
    ("numverify", "NumVerify API key"),
    ("abstract_email", "Abstract Email API key"),
    ("hibp_api_key", "HaveIBeenPwned API key"),
]


def _load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(default, dict) and isinstance(data, dict):
            merged = dict(default)
            merged.update(data)
            return merged
        return data
    except Exception:
        return dict(default) if isinstance(default, dict) else default


API = _load_json(API_FILE, API_DEFAULT)
USER = _load_json(USER_FILE, {"username": "", "email": ""})

WIDTH, HEIGHT = 1000, 650
FONT_SIZE = 20
FPS = 30
BG_COLOR = (0, 0, 0)
RED_BRIGHT = (255, 70, 90)
RED_MAIN = (255, 0, 51)
RED_DIM = (90, 0, 20)
WHITE = (255, 255, 255)

THEMES = {
    "default": ((255, 70, 90), (255, 0, 51), (90, 0, 20)),
    "red": ((255, 70, 90), (255, 0, 51), (90, 0, 20)),
    "blue": ((90, 190, 255), (0, 115, 255), (0, 35, 90)),
    "green": ((100, 255, 150), (0, 190, 85), (0, 65, 30)),
    "yellow": ((255, 235, 100), (245, 190, 0), (100, 75, 0)),
    "rainbow": ((255, 70, 90), (255, 0, 51), (90, 0, 20)),
}
LANGUAGES = ["English", "Italiano", "Русский", "Polski", "Español", "Français"]
UI_TEXT = {
    "English": {"settings": "SETTINGS", "theme": "Theme", "language": "Language",
                "credits": "Credits", "api_keys": "API Keys",
                "back": "ESC: back",
                "hint": "UP/DOWN: select   LEFT/RIGHT: change   ENTER: open",
                "network": "NETWORK", "osint": "OSINT", "utilities": "UTILITIES"},
    "Italiano": {"settings": "IMPOSTAZIONI", "theme": "Tema", "language": "Lingua",
                 "credits": "Crediti", "api_keys": "Chiavi API",
                 "back": "ESC: indietro",
                 "hint": "SU/GIU: seleziona   SINISTRA/DESTRA: cambia   INVIO: apri",
                 "network": "RETE", "osint": "OSINT", "utilities": "STRUMENTI"},
    "Русский": {"settings": "НАСТРОЙКИ", "theme": "Тема", "language": "Язык",
                "credits": "Авторы", "api_keys": "API ключи",
                "back": "ESC: назад",
                "hint": "ВВЕРХ/ВНИЗ: выбор   ВЛЕВО/ВПРАВО: изменить   ENTER: открыть",
                "network": "СЕТЬ", "osint": "OSINT", "utilities": "УТИЛИТЫ"},
    "Polski": {"settings": "USTAWIENIA", "theme": "Motyw", "language": "Język",
               "credits": "Autorzy", "api_keys": "Klucze API",
               "back": "ESC: wstecz",
               "hint": "GÓRA/DÓŁ: wybierz   LEWO/PRAWO: zmień   ENTER: otwórz",
               "network": "SIEĆ", "osint": "OSINT", "utilities": "NARZĘDZIA"},
    "Español": {"settings": "AJUSTES", "theme": "Tema", "language": "Idioma",
                "credits": "Créditos", "api_keys": "Claves API",
                "back": "ESC: volver",
                "hint": "ARRIBA/ABAJO: elegir   IZQ./DER.: cambiar   ENTER: abrir",
                "network": "RED", "osint": "OSINT", "utilities": "UTILIDADES"},
    "Français": {"settings": "PARAMÈTRES", "theme": "Thème", "language": "Langue",
                 "credits": "Crédits", "api_keys": "Clés API",
                 "back": "ESC : retour",
                 "hint": "HAUT/BAS : choisir   GAUCHE/DROITE : modifier   ENTRÉE : ouvrir",
                 "network": "RÉSEAU", "osint": "OSINT", "utilities": "OUTILS"},
}

CHARSET = (
    "日ﾊﾐﾋｰｳｼﾅﾓﾆｻﾜﾂｵﾘｱﾎﾃﾏｹﾒｴｶｷﾑﾕﾗｾﾈｽﾀﾇﾍ"
    + string.ascii_uppercase + string.digits + "#$%&*<>/\\"
)


def pick_credit_font(size):
    preferred = ["georgia", "timesnewroman", "garamond",
                 "palatinolinotype", "bookantiqua", "freeserif"]
    available = pygame.font.get_fonts()
    for name in preferred:
        if name in available:
            return pygame.font.SysFont(name, size, italic=True, bold=True)
    return pygame.font.SysFont(None, size, italic=True, bold=True)


# ---------- persistence ----------

def save_keys():
    try:
        with open(API_FILE, "w", encoding="utf-8") as f:
            json.dump(API, f, indent=2)
    except Exception:
        pass


def save_user():
    try:
        with open(USER_FILE, "w", encoding="utf-8") as f:
            json.dump(USER, f, indent=2)
    except Exception:
        pass


# ---------- boot intro (with face slot) ----------

def boot_intro(screen, clock):
    import math

    RAIN_DURATION_MS = 3400
    CREDIT_HOLD_MS = 2600
    EXIT_DURATION_MS = 900
    BOOT_BG = (4, 2, 10)
    BOOT_RED_MAIN = (255, 25, 45)
    BOOT_RED_BRIGHT = (255, 110, 120)
    CREDIT_TEXT = "FSOCIETY TOOL"
    SUBTITLE = "Fsociety Tool"

    def hsv(h, s, v):
        r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
        return int(r * 255), int(g * 255), int(b * 255)

    rain_font = pygame.font.SysFont("couriernew", FONT_SIZE, bold=True)
    credit_font = pick_credit_font(72)
    sub_font = pygame.font.SysFont("couriernew", 20, bold=True)
    prompt_font = pygame.font.SysFont("couriernew", 22, bold=True)

    # optional face image
    face_surf = None
    if os.path.exists(FACE_FILE):
        try:
            raw = pygame.image.load(FACE_FILE).convert_alpha()
            target_w = 240
            target_h = int(raw.get_height() * target_w / max(1, raw.get_width()))
            target_h = min(target_h, 260)
            face_surf = pygame.transform.smoothscale(raw, (target_w, target_h))
            tint = pygame.Surface(face_surf.get_size(), pygame.SRCALPHA)
            tint.fill((255, 0, 40, 110))
            face_surf.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        except Exception:
            face_surf = None

    cols = WIDTH // FONT_SIZE
    drops = [random.randint(-30, 0) for _ in range(cols)]
    col_hue = [random.random() for _ in range(cols)]
    col_speed = [random.uniform(0.6, 1.3) for _ in range(cols)]

    fade_surface = pygame.Surface((WIDTH, HEIGHT))
    fade_surface.set_alpha(34)
    fade_surface.fill(BOOT_BG)

    start_ticks = pygame.time.get_ticks()
    show_credit = False
    credit_alpha = 0
    pulse_t = 0.0
    hue_shift = 0.0
    credit_start = None
    prompt_ready = False
    proceed = False
    exiting = False
    exit_start = None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    pygame.quit(); sys.exit()
                elif event.key == pygame.K_SPACE:
                    show_credit = True
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and prompt_ready and not exiting:
                    exiting = True
                    exit_start = pygame.time.get_ticks()

        elapsed = pygame.time.get_ticks() - start_ticks
        if elapsed > RAIN_DURATION_MS:
            show_credit = True
        if show_credit and credit_start is None:
            credit_start = pygame.time.get_ticks()

        hue_shift += 0.0016
        screen.blit(fade_surface, (0, 0))

        step_chance = 0.035 if show_credit else 0.09
        speed_mult = 1.0
        if exiting:
            speed_mult = 1.0 + 3.0 * min(1.0, (pygame.time.get_ticks() - exit_start) / EXIT_DURATION_MS)
        for i in range(cols):
            x = i * FONT_SIZE
            y = drops[i] * FONT_SIZE
            lead_hue = (col_hue[i] + hue_shift) % 1.0
            lead_color = hsv(lead_hue, 0.35, 1.0)
            screen.blit(rain_font.render(random.choice(CHARSET), True, lead_color), (x, y))
            trail_hue = (col_hue[i] + hue_shift + 0.02) % 1.0
            trail_color = hsv(trail_hue, 0.95, 0.9)
            screen.blit(rain_font.render(random.choice(CHARSET), True, trail_color), (x, y - FONT_SIZE))
            dim_color = hsv(trail_hue, 0.9, 0.35)
            screen.blit(rain_font.render(random.choice(CHARSET), True, dim_color), (x, y - 2 * FONT_SIZE))
            if y > HEIGHT and random.random() > (1 - step_chance):
                drops[i] = 0
                col_hue[i] = random.random()
            else:
                drops[i] += col_speed[i] * speed_mult

        if show_credit:
            pulse_t += 0.09
            credit_alpha = min(255, credit_alpha + 9)
            pulse = 0.5 + 0.5 * math.sin(pulse_t)
            scale_pulse = 1.0 + 0.015 * pulse

            title_center_y = HEIGHT // 2 + (60 if face_surf else -10)

            if face_surf:
                face_copy = face_surf.copy()
                face_copy.set_alpha(credit_alpha)
                face_rect = face_copy.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 120))
                screen.blit(face_copy, face_rect)
                ring_rect = face_rect.inflate(28, 28)
                ring_surf = pygame.Surface(ring_rect.size, pygame.SRCALPHA)
                pygame.draw.rect(ring_surf, (*BOOT_RED_MAIN, min(180, credit_alpha)),
                                 ring_surf.get_rect(), 2)
                screen.blit(ring_surf, ring_rect)

            text_surf = credit_font.render(CREDIT_TEXT, True, WHITE)
            if scale_pulse != 1.0:
                w, h = text_surf.get_size()
                text_surf = pygame.transform.smoothscale(
                    text_surf, (max(1, int(w * scale_pulse)), max(1, int(h * scale_pulse)))
                )
            text_rect = text_surf.get_rect(center=(WIDTH // 2, title_center_y))

            glow_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            glow_boost = int(40 * pulse)
            for k in range(6):
                offset = 4 + k * 3
                glow_color = (min(255, BOOT_RED_MAIN[0] + glow_boost),
                              min(255, BOOT_RED_MAIN[1] + glow_boost // 2),
                              min(255, BOOT_RED_MAIN[2] + glow_boost // 2))
                glow_text = credit_font.render(CREDIT_TEXT, True, glow_color)
                glow_text.set_alpha(max(0, 90 - k * 10))
                for dx, dy in [(-offset, 0), (offset, 0), (0, -offset), (0, offset),
                               (-offset, -offset), (offset, offset)]:
                    glow_layer.blit(glow_text, text_rect.move(dx, dy), special_flags=pygame.BLEND_RGBA_ADD)
            glow_layer.set_alpha(credit_alpha)
            screen.blit(glow_layer, (0, 0))

            title_color = (BOOT_RED_MAIN[0] + int((BOOT_RED_BRIGHT[0] - BOOT_RED_MAIN[0]) * pulse),
                           BOOT_RED_MAIN[1] + int((BOOT_RED_BRIGHT[1] - BOOT_RED_MAIN[1]) * pulse),
                           BOOT_RED_MAIN[2] + int((BOOT_RED_BRIGHT[2] - BOOT_RED_MAIN[2]) * pulse))
            title_surf = credit_font.render(CREDIT_TEXT, True, title_color)
            if scale_pulse != 1.0:
                tw, th = title_surf.get_size()
                title_surf = pygame.transform.smoothscale(
                    title_surf, (max(1, int(tw * scale_pulse)), max(1, int(th * scale_pulse)))
                )
            title_surf.set_alpha(credit_alpha)
            screen.blit(title_surf, text_rect)

            sub_hue = (hue_shift * 3) % 1.0
            sub_surf = sub_font.render(SUBTITLE, True, hsv(sub_hue, 0.5, 1.0))
            sub_surf.set_alpha(credit_alpha)
            screen.blit(sub_surf, sub_surf.get_rect(center=(WIDTH // 2, title_center_y + 56)))

            if credit_start and (pygame.time.get_ticks() - credit_start) >= CREDIT_HOLD_MS:
                prompt_ready = True
            if prompt_ready:
                blink = (pygame.time.get_ticks() // 450) % 2 == 0
                if blink:
                    p_surf = prompt_font.render(
                        "Press  ENTER  to continue", True, hsv((hue_shift * 4) % 1.0, 0.6, 1.0))
                    screen.blit(p_surf, p_surf.get_rect(center=(WIDTH // 2, title_center_y + 110)))

        for y in range(0, HEIGHT, 4):
            pygame.draw.line(screen, (0, 0, 0, 18), (0, y), (WIDTH, y))

        if exiting:
            exit_elapsed = pygame.time.get_ticks() - exit_start
            exit_t = min(1.0, exit_elapsed / EXIT_DURATION_MS)
            flash_strength = max(0.0, 1.0 - exit_t * 3.5)
            if flash_strength > 0:
                flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                flash.fill((255, 235, 235, int(255 * flash_strength)))
                screen.blit(flash, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            ring_radius = int(exit_t * max(WIDTH, HEIGHT) * 0.9)
            ring_alpha = int(200 * (1.0 - exit_t))
            if ring_alpha > 0:
                ring_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                pygame.draw.circle(ring_surf, (*BOOT_RED_MAIN, ring_alpha),
                                    (WIDTH // 2, HEIGHT // 2), ring_radius, width=10)
                screen.blit(ring_surf, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            black_alpha = int(255 * (exit_t ** 1.5))
            if black_alpha > 0:
                black = pygame.Surface((WIDTH, HEIGHT))
                black.set_alpha(black_alpha)
                black.fill((0, 0, 0))
                screen.blit(black, (0, 0))
            if exit_t >= 1.0:
                proceed = True

        pygame.display.flip()
        clock.tick(60)
        if proceed:
            break


# ---------- tool definitions ----------

NETWORK_TOOLS = [
    ("Network Scan",            "scan subnet hosts"),
    ("Device Discovery",        "ARP / mDNS / SSDP sweep"),
    ("Traffic Analysis",        "sniff & parse packets"),
    ("Stress Testing",          "controlled load / rate probe"),
    ("Netcat / Socat",          "raw TCP/UDP relay & listener"),
    ("Brute WiFi",              "WPA capture attack via aircrack/hashcat"),
    ("Vuln Scanners",           "service & CVE probing"),
    ("Local Network Info",      "local IP and hostname details"),
    ("TCP Latency Probe",       "single-connection response timing"),
    ("Traceroute",              "trace the route to a host"),
    ("Gateway Discovery",       "show the system default gateway"),
    ("DDoS Attack",             "controlled TCP load generator"),
    ("Public IP Lookup",        "public egress IP and ASN metadata"),
    ("DNS Record Lookup",       "resolve A, AAAA, MX, NS and TXT records"),
    ("HTTP Reachability",       "check HTTP status, redirects and response time"),
    ("TCP Port Check",          "check one TCP port on an authorized host"),
]

OSINT_TOOLS = [
    ("Domain / DNS / Web Infra", "WHOIS, DNS, subdomains, tech"),
    ("People / Username / Social", "handle & profile correlation"),
    ("Discord Lookup by ID",       "Discord snowflake / account creation info"),
    ("Creds & Breaches",          "leaked credential lookup"),
    ("VirusTotal",               "file / URL / hash reputation"),
    ("Abstract Email",           "email validation & risk"),
    ("AbuseIPDB",                "IP reputation & reports"),
    ("URLScan",                  "webpage scan & screenshot"),
    ("NumVerify",                "phone number validation"),
    ("HTTP Security Headers",    "audit common browser security headers"),
    ("RDAP Domain Lookup",       "domain registration metadata"),
    ("SPF / DMARC Audit",        "email-domain anti-spoofing records"),
    ("DNSSEC Check",             "inspect DNSSEC DNSKEY and DS records"),
    ("TLS Certificate Inspector", "inspect a host TLS certificate"),
    ("Certificate Transparency", "search public TLS certificate records"),
]

UTILITIES = [
    ("Base64 Encode", "text -> base64"), ("Base64 Decode", "base64 -> text"),
    ("Base32 Encode", "text -> base32"), ("Base32 Decode", "base32 -> text"),
    ("Hex Encode", "text -> hex"), ("Hex Decode", "hex -> text"),
    ("URL Encode", "text -> url-encoded"), ("URL Decode", "url-encoded -> text"),
    ("MD5 Hash", "text -> md5"), ("SHA256 Hash", "text -> sha256"),
    ("ROT13", "rotate 13"), ("Reverse String", "reverse text"),
    ("Password Strength", "score a password"), ("Char / Word Count", "count chars/words/lines"),
]

WIFI_WORDLIST = os.path.join(BASE_DIR, "BIG-WPA-LIST-2")

state = {
    "mode": "hud", "tool": None, "util_sel": 0, "tool_start": 0,
    "tool_done": False, "tool_results": [], "tool_status": "",
    "util_input": "", "util_output": "", "util_ran": False,
    "panel": 0, "sel": 0, "scroll": 0, "running_thread": None,
    "input_prompt": None, "input_value": "", "input_active": False,
    "input_fields": [], "input_field_idx": 0, "multi_input": False,
    "_pending": None, "theme": "default", "language": "English",
    "settings_sel": 0, "panel_scroll": [0, 0],
    # login gate
    "login_username": USER.get("username", ""),
    "login_email": USER.get("email", ""),
    "login_field_idx": 0,
    # api settings
    "api_sel": 0, "api_edit_active": False, "api_edit_value": "",
}


def apply_theme():
    global RED_BRIGHT, RED_MAIN, RED_DIM
    RED_BRIGHT, RED_MAIN, RED_DIM = THEMES.get(state["theme"], THEMES["default"])


def update_theme_colors():
    global RED_BRIGHT, RED_MAIN, RED_DIM
    if state["theme"] != "rainbow":
        return
    hue = (time.time() * 0.22) % 1.0
    r, g, b = colorsys.hsv_to_rgb(hue, 0.78, 1.0)
    RED_BRIGHT = (int(r * 255), int(g * 255), int(b * 255))
    r, g, b = colorsys.hsv_to_rgb((hue + 0.035) % 1.0, 1.0, 0.82)
    RED_MAIN = (int(r * 255), int(g * 255), int(b * 255))
    r, g, b = colorsys.hsv_to_rgb((hue + 0.035) % 1.0, 0.9, 0.34)
    RED_DIM = (int(r * 255), int(g * 255), int(b * 255))


def ui_label(key):
    return UI_TEXT.get(state["language"], UI_TEXT["English"]).get(key, key)


# ---------- screens ----------

def draw_settings_button(screen, font):
    rect = pygame.Rect(12, 10, 142, 28)
    pygame.draw.rect(screen, RED_MAIN, rect, 2)
    label = font.render("[F] SETTINGS", True, RED_BRIGHT)
    screen.blit(label, (rect.x + 8, rect.y + 5))
    return rect


def draw_settings(screen, fonts):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    screen.blit(big.render(ui_label("settings"), True, RED_BRIGHT), (20, 58))
    options = [ui_label("theme"), ui_label("language"), ui_label("api_keys"), ui_label("credits")]
    values = [state["theme"].upper(), state["language"], "", ""]
    y = 130
    for i, label in enumerate(options):
        active = i == state["settings_sel"]
        color = RED_BRIGHT if active else RED_MAIN
        suffix = f" : {values[i]}" if values[i] else ""
        screen.blit(f.render(("> " if active else "  ") + label + suffix, True, color), (40, y))
        y += 44
    screen.blit(small.render(ui_label("hint"), True, RED_DIM), (20, HEIGHT - 48))
    screen.blit(small.render(ui_label("back"), True, RED_DIM), (20, HEIGHT - 24))


def draw_credits(screen, fonts):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    title = big.render(ui_label("credits"), True, RED_BRIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 180)))
    a = f.render("Fsociety Tool", True, RED_BRIGHT)
    b = f.render("we are fsociety", True, RED_MAIN)
    c = f.render("don't forget to give a star to the project!", True, RED_DIM)
    screen.blit(a, a.get_rect(center=(WIDTH // 2, 270)))
    screen.blit(b, b.get_rect(center=(WIDTH // 2, 310)))
    screen.blit(c, c.get_rect(center=(WIDTH // 2, 350)))
    screen.blit(small.render(ui_label("back"), True, RED_DIM), (20, HEIGHT - 24))


def draw_api_settings(screen, fonts):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    screen.blit(big.render(ui_label("api_keys"), True, RED_BRIGHT), (20, 40))
    screen.blit(small.render("stored in api.json next to the script",
                             True, RED_DIM), (20, 68))

    y = 110
    for i, (key, label) in enumerate(API_FIELDS):
        active = i == state["api_sel"]
        color = RED_BRIGHT if active else RED_MAIN
        val = API.get(key, "")
        if state["api_edit_active"] and active:
            shown = state["api_edit_value"] + ("|" if (pygame.time.get_ticks() // 500) % 2 == 0 else "")
        elif val:
            shown = val[:4] + "*" * max(0, len(val) - 4)
        else:
            shown = "(empty)"
        screen.blit(f.render(("> " if active else "  ") + label, True, color), (40, y))
        screen.blit(small.render("    " + shown[:80], True,
                                  RED_DIM if not active else RED_MAIN), (40, y + 20))
        y += 54

    hint = "[UP/DOWN] select   [ENTER] edit   [ESC] back"
    if state["api_edit_active"]:
        hint = "[ENTER] save   [ESC] cancel"
    screen.blit(small.render(hint, True, RED_DIM), (20, HEIGHT - 24))


def draw_login(screen, fonts):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    title = big.render("FSOCIETY ACCESS", True, RED_BRIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 110)))
    sub = f.render("identify yourself", True, RED_MAIN)
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 150)))

    fields = [("Username", state["login_username"]),
              ("Email",    state["login_email"])]
    y = 240
    for i, (label, val) in enumerate(fields):
        active = i == state["login_field_idx"]
        col = RED_BRIGHT if active else RED_MAIN
        screen.blit(f.render(label, True, col), (WIDTH // 2 - 200, y))
        boxr = pygame.Rect(WIDTH // 2 - 200, y + 26, 400, 32)
        pygame.draw.rect(screen, col, boxr, 2)
        cursor = "|" if active and (pygame.time.get_ticks() // 500) % 2 == 0 else ""
        shown = val[-40:]  # keep long inputs visible near cursor
        screen.blit(f.render(shown + cursor, True, RED_BRIGHT),
                    (WIDTH // 2 - 194, y + 30))
        y += 96

    screen.blit(small.render("[TAB] switch field   [ENTER] continue   [ESC] skip",
                             True, RED_DIM), (WIDTH // 2 - 200, HEIGHT - 60))


def draw_hud(screen, fonts):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    draw_settings_button(screen, f)
    header = big.render("FSOCIETY TOOL", True, RED_BRIGHT)
    screen.blit(header, header.get_rect(center=(WIDTH // 2, 22)))
    user_label = USER.get("username") or "anonymous"
    screen.blit(small.render(f"user: {user_label}", True, RED_DIM), (WIDTH - 200, 18))
    y = 48

    panel_w = (WIDTH - 60) // 2
    panels = [(ui_label("network"), NETWORK_TOOLS), (ui_label("osint"), OSINT_TOOLS)]
    for pi, (pname, tools) in enumerate(panels):
        px = 20 + pi * (panel_w + 20)
        rect = pygame.Rect(px, y, panel_w, HEIGHT - y - 70)
        pygame.draw.rect(screen, RED_MAIN, rect, 2)
        screen.blit(f.render(f"[ {pname} ]", True, RED_BRIGHT), (px + 8, y + 6))
        list_top = y + 30
        list_bottom = rect.bottom - 8
        row_height = 38
        visible_rows = max(1, (list_bottom - list_top) // row_height)
        max_scroll = max(0, len(tools) - visible_rows)

        if pi == state["panel"]:
            if state["sel"] < state["panel_scroll"][pi]:
                state["panel_scroll"][pi] = state["sel"]
            elif state["sel"] >= state["panel_scroll"][pi] + visible_rows:
                state["panel_scroll"][pi] = state["sel"] - visible_rows + 1
        state["panel_scroll"][pi] = max(0, min(max_scroll, state["panel_scroll"][pi]))

        old_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(px + 3, list_top, panel_w - 8, list_bottom - list_top))
        first = state["panel_scroll"][pi]
        last = min(len(tools), first + visible_rows)
        for i in range(first, last):
            name, desc = tools[i]
            ry = list_top + (i - first) * row_height
            active = (pi == state["panel"] and i == state["sel"])
            color = RED_BRIGHT if active else RED_MAIN
            screen.blit(f.render(f"{'>' if active else ' '} {name}", True, color), (px + 6, ry))
            screen.blit(small.render(f"    {desc}", True,
                                     RED_DIM if not active else RED_MAIN), (px + 6, ry + 16))
        screen.set_clip(old_clip)

        if len(tools) > visible_rows:
            track = pygame.Rect(rect.right - 8, list_top, 3, list_bottom - list_top)
            pygame.draw.rect(screen, RED_DIM, track)
            thumb_h = max(18, int(track.height * visible_rows / len(tools)))
            thumb_y = track.y + int((track.height - thumb_h) * state["panel_scroll"][pi] / max(1, max_scroll))
            pygame.draw.rect(screen, RED_BRIGHT if pi == state["panel"] else RED_MAIN,
                             pygame.Rect(track.x, thumb_y, track.width, thumb_h))
    uy = HEIGHT - 62
    uc = RED_BRIGHT if state["panel"] == 2 else RED_MAIN
    screen.blit(f.render(f"{'>' if state['panel'] == 2 else ' '} [ U ] UTILITIES  (encode/decode, hashes, password strength, ...)", True, uc), (20, uy))
    footer = "[UP/DOWN] move   [TAB] switch panel   [ENTER] select   [F] settings   [ESC] quit"
    footer_surf = small.render(footer, True, RED_DIM)
    screen.blit(footer_surf, footer_surf.get_rect(center=(WIDTH // 2, HEIGHT - 16)))


def draw_tool(screen, fonts, tool_name):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    screen.blit(big.render(tool_name, True, RED_BRIGHT), (20, 20))

    if state["multi_input"]:
        y = 56
        screen.blit(f.render("Multi-field input — fill all, then ENTER on last", True, RED_MAIN), (20, y)); y += 24
        for i, (label, val) in enumerate(state["input_fields"]):
            active = i == state["input_field_idx"]
            col = RED_BRIGHT if active else RED_MAIN
            screen.blit(small.render(label, True, col), (20, y)); y += 16
            boxr = pygame.Rect(20, y, WIDTH - 40, 24)
            pygame.draw.rect(screen, RED_MAIN, boxr, 2)
            disp = val + ("|" if active and (pygame.time.get_ticks() // 500) % 2 == 0 else "")
            screen.blit(small.render(disp, True, RED_BRIGHT if active else RED_DIM), (26, y + 4)); y += 32
        screen.blit(small.render("[TAB] next field   [ENTER] run   [ESC] back", True, RED_DIM), (20, HEIGHT - 24))
        return

    if state["input_active"]:
        screen.blit(f.render(state["input_prompt"] or "Input:", True, RED_MAIN), (20, 60))
        boxr = pygame.Rect(20, 82, WIDTH - 40, 28)
        pygame.draw.rect(screen, RED_MAIN, boxr, 2)
        inp_surf = f.render(state["input_value"] + ("|" if (pygame.time.get_ticks() // 500) % 2 == 0 else " "), True, RED_BRIGHT)
        screen.blit(inp_surf, (26, 86))
        screen.blit(small.render("Type input, ENTER to run, ESC back", True, RED_DIM), (20, 118))
        return

    if not state["tool_done"]:
        dots = "." * ((pygame.time.get_ticks() // 400) % 4)
        screen.blit(f.render(f"Running {tool_name}{dots}", True, RED_MAIN), (20, 60))
        if state["tool_status"]:
            screen.blit(small.render(state["tool_status"], True, RED_DIM), (20, 84))
        if tool_name in ("DDoS Attack", "Stress Testing", "Vuln Scanners"):
            for i, line in enumerate(state["tool_results"][-8:]):
                screen.blit(small.render(line, True, RED_BRIGHT), (20, 110 + i * 16))
        return

    y = 56
    screen.blit(f.render(f"Results — {tool_name}", True, RED_MAIN), (20, y)); y += 22
    lines = state["tool_results"]
    visible = lines[state["scroll"]: state["scroll"] + 26]
    for line in visible:
        col = RED_BRIGHT if (line.startswith("[+]") or "FOUND" in line or "OPEN" in line) else (RED_DIM if line.startswith("#") else RED_MAIN)
        screen.blit(small.render(line[:118], True, col), (20, y)); y += 15
    foot = "[UP/DOWN] scroll   [ESC] back" if len(lines) > 26 else "[ESC] back to HUD"
    if len(lines) > 26:
        foot = f"[UP/DOWN] scroll   ({state['scroll']+1}/{max(1,len(lines)-25)})   [ESC] back"
    screen.blit(small.render(foot, True, RED_DIM), (20, HEIGHT - 18))


def draw_utils_menu(screen, fonts):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    screen.blit(big.render(ui_label("utilities"), True, RED_BRIGHT), (20, 20))
    y = 56
    for i, (name, desc) in enumerate(UTILITIES):
        active = i == state["util_sel"]
        color = RED_BRIGHT if active else RED_MAIN
        screen.blit(f.render(f"{'>' if active else ' '} {name}", True, color), (20, y))
        screen.blit(small.render(f"    {desc}", True, RED_DIM if not active else RED_MAIN), (20, y + 16))
        y += 36
    screen.blit(small.render("[UP/DOWN] move   [ENTER] run   [ESC] back", True, RED_DIM), (20, HEIGHT - 30))


def draw_util_run(screen, fonts):
    f, big, small = fonts
    screen.fill(BG_COLOR)
    name = UTILITIES[state["util_sel"]][0]
    screen.blit(big.render(name, True, RED_BRIGHT), (20, 20))
    screen.blit(f.render("Input:", True, RED_MAIN), (20, 60))
    boxr = pygame.Rect(20, 82, WIDTH - 40, 28)
    pygame.draw.rect(screen, RED_MAIN, boxr, 2)
    inp_surf = f.render(state["util_input"] + ("|" if (pygame.time.get_ticks() // 500) % 2 == 0 else " "), True, RED_BRIGHT)
    screen.blit(inp_surf, (26, 86))
    screen.blit(small.render("Type input, ENTER to run, ESC back", True, RED_DIM), (20, 118))
    if state["util_ran"]:
        screen.blit(f.render("Output:", True, RED_MAIN), (20, 150))
        out = state["util_output"]
        y = 174
        for chunk in [out[i:i+95] for i in range(0, len(out), 95)] or [""]:
            screen.blit(small.render(chunk, True, RED_BRIGHT), (20, y)); y += 16


# ---------- tool implementations ----------

def tool_network_scan(target, results):
    results.append(f"[+] Scanning subnet: {target}")
    import ipaddress
    try:
        net = ipaddress.ip_network(target, strict=False)
        hosts = list(net.hosts())[:256]
    except Exception:
        hosts = [target]
    results.append(f"# probing {len(hosts)} hosts on 22/80/443/445/3389")
    open_hosts = []
    for h in hosts:
        for port in (22, 80, 443, 445, 3389):
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(0.3)
                if s.connect_ex((str(h), port)) == 0 and str(h) not in open_hosts:
                    open_hosts.append(str(h))
                    results.append(f"[+] {h}  UP  (port {port})")
                s.close()
            except Exception:
                pass
    if not open_hosts:
        results.append("# no live hosts found")
    results.append(f"# done — {len(open_hosts)} live hosts")


def tool_device_discovery(results):
    results.append("[+] Device discovery (ARP / mDNS / SSDP)")
    try:
        out = subprocess.check_output(["arp", "-a"], stderr=subprocess.DEVNULL, text=True, timeout=5)
        for line in out.splitlines():
            if line.strip():
                results.append(line.strip()[:110])
    except Exception:
        results.append("# arp unavailable")
    results.append("# mDNS probe...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(2)
        msg = b"\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x09_services\x07_dns-sd\x04_udp\x05local\x00\x00\x0c\x00\x01"
        sock.sendto(msg, ("224.0.0.251", 5353))
        try:
            data, addr = sock.recvfrom(4096)
            results.append(f"[+] mDNS reply from {addr[0]}")
        except socket.timeout:
            results.append("# no mDNS replies (2s)")
        sock.close()
    except Exception as e:
        results.append(f"# mDNS error: {e}")
    results.append("# SSDP M-SEARCH...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(2)
        msg = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\n"
               "MAN: \"ssdp:discover\"\r\nMX: 2\r\nST: ssdp:all\r\n\r\n")
        sock.sendto(msg.encode(), ("239.255.255.250", 1900))
        seen = set()
        while True:
            try:
                data, addr = sock.recvfrom(4096)
                if addr[0] not in seen:
                    seen.add(addr[0])
                    results.append(f"[+] SSDP device: {addr[0]}")
            except socket.timeout:
                break
        sock.close()
        if not seen:
            results.append("# no SSDP replies")
    except Exception as e:
        results.append(f"# SSDP error: {e}")


def tool_traffic_analysis(results):
    results.append("[+] Traffic analysis")
    try:
        import scapy.all as scapy
        pkts = scapy.sniff(count=60, timeout=8, store=True)
        results.append(f"# captured {len(pkts)} packets")
        from collections import Counter
        protos = Counter()
        for p in pkts:
            if p.haslayer(scapy.TCP): protos["TCP"] += 1
            elif p.haslayer(scapy.UDP): protos["UDP"] += 1
            elif p.haslayer(scapy.ICMP): protos["ICMP"] += 1
            else: protos["OTHER"] += 1
        for k, v in protos.items():
            results.append(f"  {k}: {v}")
        talkers = Counter()
        for p in pkts:
            if p.haslayer(scapy.IP):
                talkers[p[scapy.IP].src] += 1
        results.append("# top talkers:")
        for ip, c in talkers.most_common(10):
            results.append(f"  {ip}: {c}")
    except ImportError:
        results.append("# scapy not installed — pip install scapy")
    except Exception as e:
        results.append(f"# error: {e}")


def tool_stress_testing(target, results):
    results.append(f"[+] Stress testing: {target}")
    url = target if "://" in target else "http://" + target
    results.append(f"# target url: {url}")
    count = 0
    errors = 0
    start = time.time()
    end = start + 8
    while time.time() < end:
        try:
            resp = urllib.request.urlopen(url, timeout=3)
            try:
                resp.read(64)
            finally:
                try:
                    resp.close()
                except Exception:
                    pass
            count += 1
        except Exception:
            errors += 1
        if count + errors >= 500:
            break
    dur = time.time() - start
    results.append(f"# duration: {dur:.1f}s")
    results.append(f"# requests ok: {count}")
    results.append(f"# errors: {errors}")
    results.append(f"# rate: {(count/dur if dur else 0):.1f} req/s")


def tool_netcat_socat(host, results):
    results.append(f"[+] Netcat/Socat relay to {host}")
    if ":" in host:
        h, p = host.rsplit(":", 1)
        port = int(p)
    else:
        h, port = host, 80
    results.append(f"# connecting {h}:{port}")
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect((h, port))
        results.append("[+] connected")
        s.sendall(b"GET / HTTP/1.0\r\nHost: " + h.encode() + b"\r\n\r\n")
        data = b""
        while True:
            try:
                chunk = s.recv(4096)
                if not chunk:
                    break
                data += chunk
                if len(data) > 16384:
                    break
            except socket.timeout:
                break
        s.close()
        text = data.decode(errors="replace")
        for line in text.splitlines()[:40]:
            results.append("  " + line[:110])
        if not text:
            results.append("# no data received")
    except Exception as e:
        results.append(f"# error: {e}")


def tool_brute_wifi(ssid, capture, wordlist, results):
    results.append("[+] Brute WiFi")
    results.append(f"# SSID: {ssid}")
    results.append(f"# capture: {capture}")
    results.append(f"# wordlist: {wordlist}")
    if not os.path.exists(wordlist):
        results.append("# wordlist not found"); return
    if not os.path.exists(capture):
        results.append("# capture file not found — need .cap/.hccapx from airodump-ng")
        return
    if shutil.which("aircrack-ng"):
        results.append("# using aircrack-ng")
        try:
            proc = subprocess.Popen(["aircrack-ng", "-w", wordlist, "-e", ssid, capture],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in proc.stdout:
                if line.strip():
                    results.append("  " + line.rstrip()[:110])
                    if len(results) > 2000:
                        results[:] = results[-1500:]
            proc.wait()
            results.append(f"# aircrack-ng exited {proc.returncode}")
        except Exception as e:
            results.append(f"# error: {e}")
        return
    if shutil.which("hashcat"):
        results.append("# aircrack-ng not found, trying hashcat")
        out = capture + ".hccapx"
        if not os.path.exists(out) and shutil.which("cap2hccapx"):
            subprocess.run(["cap2hccapx", capture, out],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(out):
            try:
                proc = subprocess.Popen(["hashcat", "-m", "2500", out, wordlist, "--force"],
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in proc.stdout:
                    if line.strip():
                        results.append("  " + line.rstrip()[:110])
                proc.wait()
                results.append(f"# hashcat exited {proc.returncode}")
            except Exception as e:
                results.append(f"# error: {e}")
        else:
            results.append("# no .hccapx; install cap2hccapx or supply hccapx")
        return
    results.append("# neither aircrack-ng nor hashcat found")


def tool_vuln_scanners(target_inputs, results):
    target, mode_text, ports_input = target_inputs
    host = target.strip()
    if "://" in host:
        host = urllib.parse.urlparse(host).hostname or host
    if ":" in host:
        host = host.split(":")[0]
    results.append(f"[+] Vuln scan: {host}")
    try:
        ip = socket.gethostbyname(host)
        results.append(f"# IP: {ip}")
    except Exception as e:
        results.append(f"# dns error: {e}"); return

    mode = mode_text.strip()
    ports_to_scan = []
    max_limit = 60000
    timeout_val = 0.2
    if mode == "1":
        results.append("# Mode: INSERT MANUAL PORTS")
        try:
            raw = [int(p.strip()) for p in ports_input.replace(";", ",").split(",") if p.strip()]
            ports_to_scan = list(dict.fromkeys(p for p in raw if 1 <= p <= 65535))
        except ValueError:
            results.append("[!] Invalid manual ports. Using defaults.")
            ports_to_scan = [21, 22, 23, 25, 53, 80, 110, 143, 443, 445, 3389, 8080]
    else:
        results.append("# Mode: SCAN RANGE")
        try:
            requested = int(ports_input.strip())
            if requested <= 0:
                requested = 1000
        except ValueError:
            requested = 1000
        if requested > max_limit:
            results.append(f"# {requested} exceeds limit; capped at {max_limit}.")
            requested = max_limit
        ports_to_scan = list(range(1, requested + 1))

    total = len(ports_to_scan)
    if total == 0:
        results.append("[!] No ports to scan.")
        return

    num_threads = 100
    worst = (total / num_threads) * timeout_val
    best = (total / num_threads) * 0.02

    def fmt(s):
        return f"{s:.1f}s" if s < 60 else f"{int(s // 60)}m {int(s % 60)}s"

    results.append(f"# Ports to probe: {total}")
    results.append(f"# Estimated: {fmt(best)} (min) to {fmt(worst)} (max)")
    results.append("# Probing network services...")

    open_ports = []
    lock = threading.Lock()
    queue = Queue()
    for p in ports_to_scan:
        queue.put(p)

    def worker():
        while not queue.empty():
            port = queue.get()
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(timeout_val)
                if s.connect_ex((ip, port)) == 0:
                    with lock:
                        open_ports.append(port)
                        try:
                            s.sendall(b"\r\n")
                            banner = s.recv(256).decode(errors="replace").strip().replace("\r", " ").replace("\n", " ")
                        except Exception:
                            banner = ""
                        results.append(f"[+] {port}/tcp OPEN  {banner[:60]}")
                s.close()
            except Exception:
                pass
            queue.task_done()

    start = time.time()
    ts = []
    for _ in range(min(num_threads, total)):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        ts.append(t)
    for t in ts:
        t.join()

    elapsed = time.time() - start
    open_ports.sort()
    if not open_ports:
        results.append("# no open ports found")
    results.append(f"# done — {len(open_ports)} open ports in {fmt(elapsed)}")


def tool_ddos(target_and_port, results):
    target, port_text = target_and_port
    host = target.strip()
    if "://" in host:
        host = urllib.parse.urlparse(host).hostname or host
    try:
        port = int(port_text.strip())
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        port = 80
        results.append("# invalid port, defaulting to 80")

    results.append(f"[+] DDoS load generator: {host}")
    results.append(f"# host: {host}  port: {port}")
    threads = 200
    duration = 15
    results.append(f"# threads: {threads}  duration: {duration}s")
    stats = {"ok": 0, "err": 0, "running": True}
    lock = threading.Lock()

    def worker():
        endt = time.time() + duration
        while time.time() < endt and stats["running"]:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(2)
                s.connect((host, port))
                s.sendall(b"GET / HTTP/1.0\r\n\r\n")
                s.close()
                with lock:
                    stats["ok"] += 1
            except Exception:
                with lock:
                    stats["err"] += 1

    ts = []
    for _ in range(threads):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        ts.append(t)

    start = time.time()
    while time.time() - start < duration:
        time.sleep(1)
        elapsed = time.time() - start
        rps = stats["ok"] / elapsed if elapsed else 0
        state["tool_status"] = f"ok={stats['ok']} err={stats['err']} rps={rps:.0f} t={elapsed:.0f}/{duration}s"
        state["tool_results"] = [
            f"[+] DDoS load generator: {host}",
            f"# host: {host}  port: {port}",
            f"# threads: {threads}  duration: {duration}s",
            f"# elapsed: {elapsed:.0f}/{duration}s",
            f"# ok: {stats['ok']}  err: {stats['err']}",
            f"# rps: {rps:.0f}",
        ]
    stats["running"] = False
    for t in ts:
        t.join(timeout=2)
    dur = time.time() - start
    results.clear()
    results.append(f"[+] DDoS load generator: {host}")
    results.append(f"# host: {host}  port: {port}")
    results.append(f"# threads: {threads}  duration: {duration}s")
    results.append(f"# total duration: {dur:.1f}s")
    results.append(f"# requests ok: {stats['ok']}")
    results.append(f"# errors: {stats['err']}")
    results.append(f"# avg rps: {stats['ok']/dur if dur else 0:.1f}")


def tool_public_ip_lookup(results):
    results.append("[+] Public IP and network metadata")
    try:
        req = urllib.request.Request("https://api.ipify.org?format=json",
                                     headers={"User-Agent": "Fsociety-Tool/1.0"})
        with urllib.request.urlopen(req, timeout=6) as response:
            public_ip = json.loads(response.read(4096).decode("utf-8")).get("ip", "")
        if not public_ip:
            results.append("# public IP service returned nothing")
            return
        results.append(f"[+] public IP: {public_ip}")
        req = urllib.request.Request(f"https://ipwho.is/{urllib.parse.quote(public_ip)}",
                                     headers={"User-Agent": "Fsociety-Tool/1.0"})
        with urllib.request.urlopen(req, timeout=7) as response:
            data = json.loads(response.read(65536).decode("utf-8", errors="replace"))
        if not data.get("success", True):
            results.append(f"# metadata: {data.get('message', 'unavailable')}")
            return
        for key in ("type", "continent", "country", "region", "city", "connection"):
            value = data.get(key)
            if key == "connection" and isinstance(value, dict):
                value = ", ".join(str(value.get(k, "")) for k in ("isp", "org", "asn") if value.get(k))
            if value:
                results.append(f"  {key}: {value}")
    except Exception as exc:
        results.append(f"# lookup failed: {type(exc).__name__}: {exc}")


def tool_people_username(target, results):
    user = target.strip().lstrip("@")
    if not user or len(user) > 64 or not re.fullmatch(r"[A-Za-z0-9_.-]+", user):
        results.append("# enter a valid username (letters, digits, dot, underscore, hyphen)")
        return
    results.append(f"[+] Public username footprint: {user}")
    platforms = {
        "GitHub": f"https://github.com/{user}",
        "Reddit": f"https://www.reddit.com/user/{user}/",
        "Twitter/X": f"https://x.com/{user}",
        "Instagram": f"https://www.instagram.com/{user}/",
        "TikTok": f"https://www.tiktok.com/@{user}",
        "YouTube": f"https://www.youtube.com/@{user}",
        "Twitch": f"https://www.twitch.tv/{user}",
        "Medium": f"https://medium.com/@{user}",
        "npm": f"https://www.npmjs.com/~{user}",
        "PyPI": f"https://pypi.org/user/{user}/",
        "Steam": f"https://steamcommunity.com/id/{user}/",
        "Telegram": f"https://t.me/{user}",
        "Keybase": f"https://keybase.io/{user}",
        "HackerNews": f"https://news.ycombinator.com/user?id={user}",
        "GitLab": f"https://gitlab.com/{user}",
        "Codeberg": f"https://codeberg.org/{user}",
    }
    found = 0
    for name, url in platforms.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Fsociety-OSINT/1.0"})
            with urllib.request.urlopen(req, timeout=6) as response:
                if response.status < 400:
                    found += 1
                    results.append(f"[+] {name}: reachable ({response.status}) — {url}")
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                results.append(f"    {name}: not found")
            elif exc.code in (401, 403, 429):
                results.append(f"    {name}: restricted/rate-limited ({exc.code})")
            else:
                results.append(f"    {name}: HTTP {exc.code}")
        except Exception as exc:
            results.append(f"    {name}: unavailable ({type(exc).__name__})")
    results.append(f"# reachable: {found}/{len(platforms)}")
    results.append("# A reachable URL is not proof that the account belongs to a specific person.")


def tool_discord_lookup_by_id(target, results):
    from datetime import datetime, timezone
    user_id = target.strip()
    if not user_id.isascii() or not user_id.isdigit() or not 17 <= len(user_id) <= 20:
        results.append("# enter a valid Discord user ID (17–20 digits)")
        return
    snowflake = int(user_id)
    if snowflake <= 0 or snowflake >= 2 ** 64:
        results.append("# invalid Discord snowflake ID")
        return
    timestamp_ms = (snowflake >> 22) + 1420070400000
    created_at = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    worker_id = (snowflake >> 17) & 0x1F
    process_id = (snowflake >> 12) & 0x1F
    increment = snowflake & 0xFFF
    default_avatar = (snowflake >> 22) % 6
    results.append("[+] Discord Lookup by ID")
    results.append(f"  User ID: {user_id}")
    results.append(f"  Created at (UTC): {created_at:%Y-%m-%d %H:%M:%S}" + " UTC")
    results.append(f"  Default avatar index: {default_avatar}")
    results.append(f"  Snowflake worker: {worker_id}")
    results.append(f"  Snowflake process: {process_id}")
    results.append(f"  Snowflake increment: {increment}")
    results.append(f"  Profile URL: https://discord.com/users/{user_id}")
    results.append("# Username, avatar and other fields are not exposed by the ID alone.")


def tool_creds_breaches(target, results):
    results.append(f"[+] Creds & Breaches: {target}")
    email = target.strip()
    key = API.get("hibp_api_key", "") or os.getenv("HIBP_API_KEY", "")
    if key:
        try:
            req = urllib.request.Request(
                f"https://haveibeenpwned.com/api/v3/breachedaccount/{urllib.parse.quote(email)}",
                headers={"hibp-api-key": key, "User-Agent": "Fsociety-Tool/1.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read())
                results.append(f"[+] {len(data)} breaches found:")
                for b in data[:20]:
                    results.append(f"  - {b.get('Name')} ({b.get('BreachDate')})")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                results.append("[+] no breaches found (HIBP)")
            else:
                results.append(f"# HIBP HTTP {e.code}")
        except Exception as e:
            results.append(f"# HIBP error: {e}")
    else:
        results.append("# HIBP key not set — configure in Settings > API Keys")
    grav = hashlib.md5(email.strip().lower().encode()).hexdigest()
    results.append(f"# gravatar hash: {grav}")


def tool_virustotal(target, results):
    results.append(f"[+] VirusTotal: {target}")
    key = API.get("virustotal", "")
    if not key:
        results.append("# VirusTotal key not set — configure in Settings > API Keys")
        return
    if target.startswith("http"):
        url_id = base64.urlsafe_b64encode(target.encode()).decode().rstrip("=")
        endpoint = f"https://www.virustotal.com/api/v3/urls/{url_id}"
    elif "." in target and not target.replace(".", "").isdigit():
        endpoint = f"https://www.virustotal.com/api/v3/domains/{target}"
    else:
        endpoint = f"https://www.virustotal.com/api/v3/ip_addresses/{target}"
    req = urllib.request.Request(endpoint, headers={"x-apikey": key})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
            attrs = data.get("data", {}).get("attributes", {})
            results.append(f"[+] reputation: {attrs.get('reputation')}")
            for k, v in attrs.get("last_analysis_stats", {}).items():
                results.append(f"  {k}: {v}")
    except Exception as e:
        results.append(f"# error: {e}")


def tool_abstract_email(target, results):
    results.append(f"[+] Abstract Email: {target}")
    key = API.get("abstract_email", "")
    if not key:
        results.append("# Abstract key not set — configure in Settings > API Keys")
        return
    url = f"https://emailvalidation.abstractapi.com/v1/?api_key={key}&email={urllib.parse.quote(target)}"
    try:
        with urllib.request.urlopen(url, timeout=8) as r:
            data = json.loads(r.read())
            for k in ["email", "autocorrect", "deliverability", "quality_score", "is_valid_format",
                      "is_free_email", "is_disposable_email", "is_role_email", "is_catchall_email"]:
                if k in data:
                    results.append(f"  {k}: {data[k]}")
    except Exception as e:
        results.append(f"# error: {e}")


def tool_abuseipdb(target, results):
    results.append(f"[+] AbuseIPDB: {target}")
    key = API.get("abuseipdb", "")
    if not key:
        results.append("# AbuseIPDB key not set — configure in Settings > API Keys")
        return
    url = f"https://api.abuseipdb.com/api/v2/check?ipAddress={target}&maxAgeInDays=90"
    req = urllib.request.Request(url, headers={"Key": key, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read()).get("data", {})
            for k in ["ipAddress", "isPublic", "ipVersion", "isWhitelisted", "abuseConfidenceScore",
                      "countryCode", "usageType", "isp", "domain", "totalReports"]:
                if k in data:
                    results.append(f"  {k}: {data[k]}")
    except Exception as e:
        results.append(f"# error: {e}")


def tool_urlscan(target, results):
    results.append(f"[+] URLScan: {target}")
    key = API.get("urlscan", "")
    payload = {"url": target, "visibility": "public"}
    headers = {"Content-Type": "application/json"}
    if key:
        headers["API-Key"] = key
    req = urllib.request.Request("https://urlscan.io/api/v1/scan/",
                                 data=json.dumps(payload).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
            results.append(f"[+] scan submitted: {data.get('message')}")
            results.append(f"  uuid: {data.get('uuid')}")
            results.append(f"  result: {data.get('result')}")
    except Exception as e:
        results.append(f"# error: {e}")


def tool_numverify(target, results):
    results.append(f"[+] NumVerify: {target}")
    key = API.get("numverify", "")
    if not key:
        results.append("# NumVerify key not set — configure in Settings > API Keys")
        return
    url = f"https://apilayer.net/api/validate?access_key={urllib.parse.quote(key)}&number={urllib.parse.quote(target)}"
    try:
        with urllib.request.urlopen(url, timeout=8) as r:
            data = json.loads(r.read())
            for k in ["valid", "number", "local_format", "international_format", "country_prefix",
                      "country_code", "country_name", "location", "carrier", "line_type"]:
                if k in data:
                    results.append(f"  {k}: {data[k]}")
    except Exception as e:
        results.append(f"# error: {e}")


def tool_local_network_info(results):
    import platform
    results.append("[+] Local network information")
    results.append(f"# hostname: {socket.gethostname()}")
    results.append(f"# platform: {platform.system()} {platform.release()}")
    seen = set()
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, type=socket.SOCK_STREAM):
            address = item[4][0]
            if address not in seen:
                seen.add(address)
                results.append(f"  address: {address}")
    except OSError as exc:
        results.append(f"# address lookup: {exc}")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 80))
            results.append(f"  outbound IPv4: {probe.getsockname()[0]}")
    except OSError as exc:
        results.append(f"# outbound IPv4 unavailable: {exc}")


def tool_tcp_latency(target, results):
    raw = target.strip()
    host, port_text = (raw.rsplit(":", 1) if ":" in raw else (raw, "443"))
    try:
        port = int(port_text)
        if not 1 <= port <= 65535:
            raise ValueError("port must be between 1 and 65535")
    except ValueError as exc:
        results.append(f"# invalid port: {exc}")
        return
    results.append(f"[+] TCP latency: {host}:{port}")
    started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=4):
            elapsed = (time.perf_counter() - started) * 1000
        results.append(f"[+] handshake: {elapsed:.1f} ms")
    except OSError as exc:
        results.append(f"# connection failed: {exc}")


def _normalize_domain(value):
    candidate = value.strip()
    if "://" in candidate:
        candidate = urllib.parse.urlparse(candidate).hostname or ""
    candidate = candidate.rstrip(".").lower()
    if not candidate or any(ch.isspace() for ch in candidate):
        raise ValueError("enter a valid domain name")
    return candidate


def tool_http_security_headers(target, results):
    url = target.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        results.append("# invalid URL")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Fsociety-Tool/1.0"}, method="GET")
    results.append(f"[+] HTTP security headers: {parsed.hostname}")
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            headers = response.headers
            results.append(f"# HTTP status: {response.status}")
            checks = {
                "Strict-Transport-Security": "HSTS",
                "Content-Security-Policy": "CSP",
                "X-Content-Type-Options": "MIME sniffing protection",
                "X-Frame-Options": "Clickjacking protection",
                "Referrer-Policy": "Referrer policy",
                "Permissions-Policy": "Permissions policy",
            }
            for header, label in checks.items():
                value = headers.get(header)
                results.append(("[+] " if value else "[!] ") + f"{label}: {value if value else 'not present'}")
            server = headers.get("Server")
            if server:
                results.append(f"# Server banner: {server}")
    except Exception as exc:
        results.append(f"# request failed: {exc}")


def tool_rdap_domain(target, results):
    domain = _normalize_domain(target)
    results.append(f"[+] RDAP: {domain}")
    req = urllib.request.Request(f"https://rdap.org/domain/{urllib.parse.quote(domain)}",
                                 headers={"Accept": "application/rdap+json",
                                          "User-Agent": "Fsociety-Tool/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read(1_000_000).decode("utf-8", errors="replace"))
        results.append(f"# handle: {data.get('handle', 'n/a')}")
        for event in data.get("events", []):
            results.append(f"  {event.get('eventAction', 'event')}: {event.get('eventDate', '')}")
        for ns in data.get("nameservers", [])[:12]:
            if ns.get("ldhName"):
                results.append(f"  nameserver: {ns['ldhName']}")
        statuses = data.get("status", [])
        if statuses:
            results.append("# status: " + ", ".join(statuses[:12]))
    except Exception as exc:
        results.append(f"# RDAP failed: {exc}")


def tool_spf_dmarc_audit(target, results):
    domain = _normalize_domain(target)
    results.append(f"[+] SPF / DMARC: {domain}")
    try:
        import dns.resolver
    except ImportError:
        results.append("# dnspython not installed — pip install dnspython")
        return
    for name, label in ((domain, "SPF"), (f"_dmarc.{domain}", "DMARC")):
        try:
            answers = dns.resolver.resolve(name, "TXT", lifetime=4)
            records = [b"".join(part for part in r.strings).decode("utf-8", errors="replace") for r in answers]
            matching = [r for r in records if ("v=spf1" in r.lower() if label == "SPF" else "v=dmarc1" in r.lower())]
            if matching:
                for record in matching:
                    results.append(f"[+] {label}: {record[:240]}")
            else:
                results.append(f"[!] {label}: TXT found, no {label} policy")
        except Exception as exc:
            results.append(f"[!] {label}: lookup error ({type(exc).__name__})")


def tool_traceroute(target, results):
    import platform
    host = target.strip()
    if not host or any(c.isspace() for c in host):
        results.append("# enter a valid host or IP")
        return
    system = platform.system().lower()
    if system == "windows":
        cmd = ["tracert", "-d", "-h", "12", "-w", "1000", host]
    elif shutil.which("traceroute"):
        cmd = ["traceroute", "-m", "12", "-w", "1", host]
    elif shutil.which("tracepath"):
        cmd = ["tracepath", "-m", "12", host]
    else:
        results.append("# traceroute/tracepath not installed")
        return
    results.append(f"[+] Traceroute: {host}")
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        for line in (proc.stdout or proc.stderr).splitlines()[:18]:
            results.append(line[:110])
        results.append(f"# exit code: {proc.returncode}")
    except subprocess.TimeoutExpired:
        results.append("# traceroute timed out")
    except OSError as exc:
        results.append(f"# traceroute error: {exc}")


def tool_gateway_discovery(results):
    import platform
    system = platform.system().lower()
    results.append("[+] Default gateway")
    try:
        if system == "windows":
            out = subprocess.run(["ipconfig"], capture_output=True, text=True, timeout=5, check=False)
            lines = [line.strip() for line in out.stdout.splitlines()
                     if "Default Gateway" in line or "Gateway predefinito" in line]
            results.extend(lines or ["# gateway not found in ipconfig"])
        elif system == "darwin":
            out = subprocess.run(["route", "-n", "get", "default"], capture_output=True,
                                 text=True, timeout=5, check=True)
            lines = [line.strip() for line in out.stdout.splitlines() if "gateway:" in line]
            results.extend(lines or ["# gateway not found"])
        else:
            found = []
            with open("/proc/net/route", encoding="utf-8") as rf:
                next(rf, None)
                for line in rf:
                    f = line.split()
                    if len(f) > 2 and f[1] == "00000000":
                        gw = socket.inet_ntoa(bytes.fromhex(f[2])[::-1])
                        found.append(f"[+] interface {f[0]} — gateway {gw}")
            results.extend(found or ["# default gateway not found"])
    except Exception as exc:
        results.append(f"# gateway lookup error: {exc}")


def tool_dnssec_check(target, results):
    try:
        import dns.resolver
    except ImportError:
        results.append("# dnspython not installed — pip install dnspython")
        return
    domain = _normalize_domain(target)
    results.append(f"[+] DNSSEC: {domain}")
    for record_type in ("DNSKEY", "DS"):
        try:
            answers = dns.resolver.resolve(domain, record_type, lifetime=5)
            records = list(answers)
            results.append(f"[+] {record_type}: {len(records)} record(s)")
            for record in records[:8]:
                results.append("  " + str(record)[:105])
        except Exception as exc:
            results.append(f"[!] {record_type}: unavailable ({type(exc).__name__})")
    results.append("# Record presence alone is not proof of DNSSEC validation.")


def tool_tls_certificate_inspector(target, results):
    raw = target.strip()
    host, port_text = (raw.rsplit(":", 1) if ":" in raw else (raw, "443"))
    try:
        port = int(port_text)
        if not 1 <= port <= 65535:
            raise ValueError("port out of range")
    except ValueError as exc:
        results.append(f"# invalid port: {exc}")
        return
    results.append(f"[+] TLS cert: {host}:{port}")
    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=host) as tls:
                cert = tls.getpeercert()
                results.append(f"# TLS version: {tls.version()}")
                results.append(f"# cipher: {tls.cipher()}")
                results.append(f"# subject: {cert.get('subject')}")
                results.append(f"# issuer: {cert.get('issuer')}")
                results.append(f"# valid from: {cert.get('notBefore')}")
                results.append(f"# valid until: {cert.get('notAfter')}")
                for kind, value in cert.get("subjectAltName", ())[:10]:
                    results.append(f"  SAN {kind}: {value}")
    except Exception as exc:
        results.append(f"# TLS inspection failed: {exc}")


def tool_certificate_transparency(target, results):
    domain = _normalize_domain(target)
    results.append(f"[+] Certificate Transparency: {domain}")
    url = "https://crt.sh/?" + urllib.parse.urlencode({"q": "%." + domain, "output": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "Fsociety-Tool/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as response:
            data = json.loads(response.read(2_000_000).decode("utf-8", errors="replace"))
        unique = {}
        for item in data:
            for name in item.get("name_value", "").splitlines():
                name = name.strip().lower().lstrip("*.")
                if name == domain or name.endswith("." + domain):
                    unique[name] = item.get("not_before", "")
        results.append(f"[+] unique names: {len(unique)}")
        for name, first_seen in sorted(unique.items())[:100]:
            results.append(f"  {name}  (cert date: {first_seen or 'unknown'})")
        if len(unique) > 100:
            results.append(f"# showing first 100 of {len(unique)}")
        results.append("# Public cert records are historical clues, not proof of active hosts.")
    except Exception as exc:
        results.append(f"# CT failed: {type(exc).__name__}: {exc}")


def tool_dns_record_lookup(target, results):
    domain = _normalize_domain(target)
    results.append(f"[+] DNS records: {domain}")
    try:
        import dns.resolver
    except ImportError:
        results.append("# dnspython not installed — pip install dnspython")
        return
    for record_type in ("A", "AAAA", "MX", "NS", "TXT"):
        try:
            answers = dns.resolver.resolve(domain, record_type, lifetime=4)
            for answer in list(answers)[:12]:
                results.append(f"  {record_type}: {str(answer)[:180]}")
        except Exception as exc:
            results.append(f"  {record_type}: unavailable ({type(exc).__name__})")


def tool_domain_dns(target, results):
    """Combined domain + DNS + web infra lookup (used by OSINT 'Domain / DNS / Web Infra')."""
    try:
        domain = _normalize_domain(target)
    except ValueError as exc:
        results.append(f"# {exc}")
        return
    results.append(f"[+] Domain / DNS / Web infrastructure: {domain}")

    try:
        ip = socket.gethostbyname(domain)
        results.append(f"[+] A: {ip}")
    except Exception as exc:
        results.append(f"[!] A: unavailable ({type(exc).__name__})")

    try:
        import dns.resolver
        for rtype in ("AAAA", "MX", "NS", "TXT"):
            try:
                answers = dns.resolver.resolve(domain, rtype, lifetime=4)
                for answer in list(answers)[:8]:
                    results.append(f"  {rtype}: {str(answer)[:160]}")
            except Exception:
                pass
    except ImportError:
        results.append("# dnspython not installed — skipping AAAA/MX/NS/TXT")

    for scheme in ("https", "http"):
        try:
            url = f"{scheme}://{domain}"
            req = urllib.request.Request(url, headers={"User-Agent": "Fsociety-Tool/1.0"}, method="HEAD")
            with urllib.request.urlopen(req, timeout=6) as r:
                results.append(f"[+] {scheme.upper()}: HTTP {r.status}")
                server = r.headers.get("Server")
                if server:
                    results.append(f"  Server: {server}")
                break
        except urllib.error.HTTPError as exc:
            results.append(f"[+] {scheme.upper()}: HTTP {exc.code}")
            break
        except Exception as exc:
            results.append(f"[!] {scheme.upper()}: {type(exc).__name__}")


def tool_http_reachability(target, results):
    url = target.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        results.append("# invalid URL")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Fsociety-Tool/1.0"}, method="GET")
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            elapsed = (time.perf_counter() - started) * 1000
            results.append(f"[+] reachable: {parsed.hostname}")
            results.append(f"# HTTP status: {response.status}")
            results.append(f"# final URL: {response.geturl()[:180]}")
            results.append(f"# content type: {response.headers.get('Content-Type', 'unknown')}")
            results.append(f"# response time: {elapsed:.1f} ms")
    except urllib.error.HTTPError as exc:
        elapsed = (time.perf_counter() - started) * 1000
        results.append(f"[+] server responded with HTTP {exc.code}")
        results.append(f"# response time: {elapsed:.1f} ms")
    except Exception as exc:
        results.append(f"# request failed: {type(exc).__name__}: {exc}")


def tool_tcp_port_check(target, results):
    raw = target.strip()
    host, port_text = (raw.rsplit(":", 1) if ":" in raw else (raw, "443"))
    try:
        port = int(port_text)
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        results.append("# enter host:port with a port between 1 and 65535")
        return
    results.append(f"[+] TCP port check: {host}:{port}")
    started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=3):
            elapsed = (time.perf_counter() - started) * 1000
        results.append(f"[+] {host}:{port} is open")
        results.append(f"# connect time: {elapsed:.1f} ms")
    except ConnectionRefusedError:
        results.append("[!] connection refused — host reachable, port closed")
    except socket.timeout:
        results.append("# connection timed out")
    except OSError as exc:
        results.append(f"# connection failed: {exc}")


# ---------- dispatch ----------

def make_runner(tool_name):
    def runner(results):
        if tool_name == "Network Scan":
            state["input_prompt"] = "Target subnet/IP (e.g. 192.168.1.0/24):"
            state["input_active"] = True
            state["_pending"] = ("network_scan", results); return
        if tool_name == "Device Discovery":
            tool_device_discovery(results); return
        if tool_name == "Traffic Analysis":
            tool_traffic_analysis(results); return
        if tool_name == "Stress Testing":
            state["input_prompt"] = "Target URL/host:"
            state["input_active"] = True
            state["_pending"] = ("stress", results); return
        if tool_name == "Netcat / Socat":
            state["input_prompt"] = "host:port (e.g. example.com:80):"
            state["input_active"] = True
            state["_pending"] = ("netcat", results); return
        if tool_name == "Brute WiFi":
            state["multi_input"] = True
            state["input_fields"] = [
                ("SSID:", ""),
                ("Capture file (.cap/.hccapx) path:", ""),
                ("Wordlist path:", WIFI_WORDLIST),
            ]
            state["input_field_idx"] = 0
            state["_pending"] = ("brute_wifi", results); return
        if tool_name == "Vuln Scanners":
            state["multi_input"] = True
            state["input_fields"] = [
                ("Target host/IP:", ""),
                ("Mode (1 = manual ports, 2 = scan range):", "2"),
                ("Ports input (e.g. 80,443 for Mode 1, or 1000 for Mode 2):", "1000"),
            ]
            state["input_field_idx"] = 0
            state["_pending"] = ("vuln", results); return
        if tool_name == "Local Network Info":
            tool_local_network_info(results); return
        if tool_name == "TCP Latency Probe":
            state["input_prompt"] = "Host or host:port (default port 443):"
            state["input_active"] = True
            state["_pending"] = ("tcp_latency", results); return
        if tool_name == "Traceroute":
            state["input_prompt"] = "Host or domain:"
            state["input_active"] = True
            state["_pending"] = ("traceroute", results); return
        if tool_name == "Public IP Lookup":
            tool_public_ip_lookup(results); return
        if tool_name == "Gateway Discovery":
            tool_gateway_discovery(results); return
        if tool_name == "DNSSEC Check":
            state["input_prompt"] = "Domain (e.g. example.com):"
            state["input_active"] = True
            state["_pending"] = ("dnssec", results); return
        if tool_name == "TLS Certificate Inspector":
            state["input_prompt"] = "Host or host:port:"
            state["input_active"] = True
            state["_pending"] = ("tls_inspector", results); return
        if tool_name == "DDoS Attack":
            state["multi_input"] = True
            state["input_fields"] = [
                ("Target URL/IP:", ""),
                ("Port to attack (e.g. 80, 443, 8080):", ""),
            ]
            state["input_field_idx"] = 0
            state["_pending"] = ("ddos", results); return

        if tool_name == "DNS Record Lookup":
            state["input_prompt"] = "Domain (e.g. example.com):"
            state["input_active"] = True
            state["_pending"] = ("dns_records", results); return
        if tool_name == "HTTP Reachability":
            state["input_prompt"] = "Website URL or domain:"
            state["input_active"] = True
            state["_pending"] = ("http_reachability", results); return
        if tool_name == "TCP Port Check":
            state["input_prompt"] = "Host:port (e.g. example.com:443):"
            state["input_active"] = True
            state["_pending"] = ("tcp_port_check", results); return

        if tool_name == "Domain / DNS / Web Infra":
            state["input_prompt"] = "Domain (e.g. example.com):"
            state["input_active"] = True
            state["_pending"] = ("domain", results); return
        if tool_name == "People / Username / Social":
            state["input_prompt"] = "Username:"
            state["input_active"] = True
            state["_pending"] = ("people", results); return
        if tool_name == "Discord Lookup by ID":
            state["input_prompt"] = "Discord User ID (17–20 digits):"
            state["input_active"] = True
            state["_pending"] = ("discord_lookup", results); return
        if tool_name == "Creds & Breaches":
            state["input_prompt"] = "Email:"
            state["input_active"] = True
            state["_pending"] = ("creds", results); return
        if tool_name == "VirusTotal":
            state["input_prompt"] = "URL / IP / domain / hash:"
            state["input_active"] = True
            state["_pending"] = ("virustotal", results); return
        if tool_name == "Abstract Email":
            state["input_prompt"] = "Email:"
            state["input_active"] = True
            state["_pending"] = ("abstract", results); return
        if tool_name == "AbuseIPDB":
            state["input_prompt"] = "IP address:"
            state["input_active"] = True
            state["_pending"] = ("abuseipdb", results); return
        if tool_name == "URLScan":
            state["input_prompt"] = "URL:"
            state["input_active"] = True
            state["_pending"] = ("urlscan", results); return
        if tool_name == "HTTP Security Headers":
            state["input_prompt"] = "Website URL or domain:"
            state["input_active"] = True
            state["_pending"] = ("http_headers", results); return
        if tool_name == "RDAP Domain Lookup":
            state["input_prompt"] = "Domain (e.g. example.com):"
            state["input_active"] = True
            state["_pending"] = ("rdap", results); return
        if tool_name == "SPF / DMARC Audit":
            state["input_prompt"] = "Domain (e.g. example.com):"
            state["input_active"] = True
            state["_pending"] = ("spf_dmarc", results); return
        if tool_name == "NumVerify":
            state["input_prompt"] = "Phone number:"
            state["input_active"] = True
            state["_pending"] = ("numverify", results); return
        if tool_name == "Certificate Transparency":
            state["input_prompt"] = "Domain (e.g. example.com):"
            state["input_active"] = True
            state["_pending"] = ("certificate_transparency", results); return
        results.append(f"# unknown tool: {tool_name}")
    return runner


def dispatch_pending(kind, value, results):
    if kind == "network_scan": tool_network_scan(value, results)
    elif kind == "stress": tool_stress_testing(value, results)
    elif kind == "netcat": tool_netcat_socat(value, results)
    elif kind == "brute_wifi":
        ssid, capture, wordlist = value
        tool_brute_wifi(ssid, capture, wordlist, results)
    elif kind == "vuln": tool_vuln_scanners(value, results)
    elif kind == "ddos": tool_ddos(value, results)
    elif kind == "tcp_latency": tool_tcp_latency(value, results)
    elif kind == "traceroute": tool_traceroute(value, results)
    elif kind == "certificate_transparency": tool_certificate_transparency(value, results)
    elif kind == "dnssec": tool_dnssec_check(value, results)
    elif kind == "tls_inspector": tool_tls_certificate_inspector(value, results)
    elif kind == "dns_records": tool_dns_record_lookup(value, results)
    elif kind == "http_reachability": tool_http_reachability(value, results)
    elif kind == "tcp_port_check": tool_tcp_port_check(value, results)
    elif kind == "http_headers": tool_http_security_headers(value, results)
    elif kind == "rdap": tool_rdap_domain(value, results)
    elif kind == "spf_dmarc": tool_spf_dmarc_audit(value, results)
    elif kind == "domain": tool_domain_dns(value, results)
    elif kind == "people": tool_people_username(value, results)
    elif kind == "discord_lookup": tool_discord_lookup_by_id(value, results)
    elif kind == "creds": tool_creds_breaches(value, results)
    elif kind == "virustotal": tool_virustotal(value, results)
    elif kind == "abstract": tool_abstract_email(value, results)
    elif kind == "abuseipdb": tool_abuseipdb(value, results)
    elif kind == "urlscan": tool_urlscan(value, results)
    elif kind == "numverify": tool_numverify(value, results)


def start_tool(tool_name):
    state["tool"] = tool_name
    state["tool_start"] = pygame.time.get_ticks()
    state["tool_done"] = False
    state["tool_results"] = []
    state["tool_status"] = ""
    state["scroll"] = 0
    state["input_active"] = False
    state["input_value"] = ""
    state["multi_input"] = False
    state["input_fields"] = []
    state["input_field_idx"] = 0
    state["_pending"] = None
    runner = make_runner(tool_name)

    def worker():
        try:
            runner(state["tool_results"])
        except Exception as e:
            state["tool_results"].append(f"# error: {e}")
        if not state["input_active"] and not state["multi_input"]:
            state["tool_done"] = True

    t = threading.Thread(target=worker, daemon=True)
    state["running_thread"] = t
    t.start()


def run_util(name, inp):
    try:
        if name == "Base64 Encode": return base64.b64encode(inp.encode()).decode()
        if name == "Base64 Decode": return base64.b64decode(inp.encode(), validate=True).decode(errors="replace")
        if name == "Base32 Encode": return base64.b32encode(inp.encode()).decode()
        if name == "Base32 Decode": return base64.b32decode(inp.encode()).decode(errors="replace")
        if name == "Hex Encode": return inp.encode().hex()
        if name == "Hex Decode": return bytes.fromhex(inp.strip()).decode(errors="replace")
        if name == "URL Encode": return urllib.parse.quote(inp)
        if name == "URL Decode": return urllib.parse.unquote(inp)
        if name == "MD5 Hash": return hashlib.md5(inp.encode()).hexdigest()
        if name == "SHA256 Hash": return hashlib.sha256(inp.encode()).hexdigest()
        if name == "ROT13":
            import codecs; return codecs.encode(inp, "rot13")
        if name == "Reverse String": return inp[::-1]
        if name == "Password Strength":
            score = 0
            if len(inp) >= 8: score += 1
            if len(inp) >= 12: score += 1
            if any(c.isdigit() for c in inp): score += 1
            if any(c.isupper() for c in inp): score += 1
            if any(c.islower() for c in inp): score += 1
            if any(not c.isalnum() for c in inp): score += 1
            labels = ["very weak", "weak", "fair", "good", "strong", "very strong"]
            return f"score {score}/6 — {labels[min(score, 5)]}"
        if name == "Char / Word Count":
            return f"chars={len(inp)}  words={len(inp.split())}  lines={inp.count(chr(10)) + (1 if inp else 0)}"
    except Exception as e:
        return f"error: {e}"
    return ""


# ---------- main loop ----------

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Fsociety Tool")
    clock = pygame.time.Clock()
    fonts = (pygame.font.SysFont("couriernew", 16, bold=True),
             pygame.font.SysFont("couriernew", 22, bold=True),
             pygame.font.SysFont("couriernew", 13))

    boot_intro(screen, clock)

    # first-run login gate (only when user.json is empty)
    if not (USER.get("username") and USER.get("email")):
        state["mode"] = "login"
    else:
        state["mode"] = "hud"

    apply_theme()
    running = True
    try:
        while running:
            update_theme_colors()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if state["mode"] == "hud" and pygame.Rect(12, 10, 142, 28).collidepoint(event.pos):
                        state["mode"] = "settings"
                elif event.type == pygame.KEYDOWN:
                    if state["mode"] == "login":
                        if event.key == pygame.K_ESCAPE:
                            state["mode"] = "hud"
                        elif event.key == pygame.K_TAB:
                            state["login_field_idx"] = (state["login_field_idx"] + 1) % 2
                        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            if state["login_field_idx"] == 0:
                                state["login_field_idx"] = 1
                            else:
                                USER["username"] = state["login_username"].strip()
                                USER["email"] = state["login_email"].strip()
                                save_user()
                                state["mode"] = "hud"
                        elif event.key == pygame.K_BACKSPACE:
                            if state["login_field_idx"] == 0:
                                state["login_username"] = state["login_username"][:-1]
                            else:
                                state["login_email"] = state["login_email"][:-1]
                        elif event.unicode and event.unicode.isprintable():
                            if state["login_field_idx"] == 0:
                                state["login_username"] += event.unicode
                            else:
                                state["login_email"] += event.unicode
                    elif state["mode"] == "api_settings":
                        if state["api_edit_active"]:
                            if event.key == pygame.K_ESCAPE:
                                state["api_edit_active"] = False
                                state["api_edit_value"] = ""
                            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                                key = API_FIELDS[state["api_sel"]][0]
                                API[key] = state["api_edit_value"].strip()
                                save_keys()
                                state["api_edit_active"] = False
                                state["api_edit_value"] = ""
                            elif event.key == pygame.K_BACKSPACE:
                                state["api_edit_value"] = state["api_edit_value"][:-1]
                            elif event.unicode and event.unicode.isprintable():
                                state["api_edit_value"] += event.unicode
                        else:
                            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                                state["mode"] = "settings"
                            elif event.key == pygame.K_UP:
                                state["api_sel"] = max(0, state["api_sel"] - 1)
                            elif event.key == pygame.K_DOWN:
                                state["api_sel"] = min(len(API_FIELDS) - 1, state["api_sel"] + 1)
                            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                                key = API_FIELDS[state["api_sel"]][0]
                                state["api_edit_value"] = API.get(key, "")
                                state["api_edit_active"] = True
                    elif state["mode"] == "hud":
                        if event.key == pygame.K_f:
                            state["mode"] = "settings"
                        elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                            running = False
                        elif event.key == pygame.K_TAB:
                            state["panel"] = (state["panel"] + 1) % 3
                            state["sel"] = 0
                        elif event.key == pygame.K_UP:
                            if state["panel"] in (0, 1):
                                state["sel"] = max(0, state["sel"] - 1)
                        elif event.key == pygame.K_DOWN:
                            if state["panel"] in (0, 1):
                                cur_list = NETWORK_TOOLS if state["panel"] == 0 else OSINT_TOOLS
                                state["sel"] = min(len(cur_list) - 1, state["sel"] + 1)
                        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            if state["panel"] == 2:
                                state["mode"] = "utils_menu"
                            else:
                                cur_list = NETWORK_TOOLS if state["panel"] == 0 else OSINT_TOOLS
                                start_tool(cur_list[state["sel"]][0])
                                state["mode"] = "tool"
                    elif state["mode"] == "settings":
                        if event.key in (pygame.K_ESCAPE, pygame.K_q):
                            state["mode"] = "hud"
                        elif event.key == pygame.K_UP:
                            state["settings_sel"] = (state["settings_sel"] - 1) % 4
                        elif event.key == pygame.K_DOWN:
                            state["settings_sel"] = (state["settings_sel"] + 1) % 4
                        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_KP_ENTER):
                            if state["settings_sel"] == 0:
                                theme_names = list(THEMES)
                                idx = theme_names.index(state["theme"])
                                step = -1 if event.key == pygame.K_LEFT else 1
                                state["theme"] = theme_names[(idx + step) % len(theme_names)]
                                apply_theme()
                            elif state["settings_sel"] == 1:
                                idx = LANGUAGES.index(state["language"])
                                step = -1 if event.key == pygame.K_LEFT else 1
                                state["language"] = LANGUAGES[(idx + step) % len(LANGUAGES)]
                            elif state["settings_sel"] == 2:
                                state["mode"] = "api_settings"
                                state["api_sel"] = 0
                                state["api_edit_active"] = False
                            else:
                                state["mode"] = "credits"
                    elif state["mode"] == "credits":
                        if event.key in (pygame.K_ESCAPE, pygame.K_q, pygame.K_RETURN, pygame.K_KP_ENTER):
                            state["mode"] = "settings"
                    elif state["mode"] == "tool":
                        if state["multi_input"]:
                            if event.key == pygame.K_ESCAPE:
                                state["multi_input"] = False
                                state["mode"] = "hud"
                            elif event.key == pygame.K_TAB:
                                state["input_field_idx"] = (state["input_field_idx"] + 1) % len(state["input_fields"])
                            elif event.key == pygame.K_RETURN:
                                if state["input_field_idx"] == len(state["input_fields"]) - 1:
                                    vals = [v for _, v in state["input_fields"]]
                                    state["multi_input"] = False
                                    state["tool_results"].append(f"# inputs: {vals}")
                                    pending = state["_pending"]

                                    def worker():
                                        try:
                                            dispatch_pending(pending[0], tuple(vals), state["tool_results"])
                                        except Exception as e:
                                            state["tool_results"].append(f"# error: {e}")
                                        state["tool_done"] = True
                                    threading.Thread(target=worker, daemon=True).start()
                                else:
                                    state["input_field_idx"] += 1
                            elif event.key == pygame.K_BACKSPACE:
                                i = state["input_field_idx"]
                                state["input_fields"][i] = (state["input_fields"][i][0],
                                                            state["input_fields"][i][1][:-1])
                            elif event.unicode and event.unicode.isprintable():
                                i = state["input_field_idx"]
                                state["input_fields"][i] = (state["input_fields"][i][0],
                                                            state["input_fields"][i][1] + event.unicode)
                        elif state["input_active"]:
                            if event.key == pygame.K_ESCAPE:
                                state["input_active"] = False
                                state["mode"] = "hud"
                            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                                val = state["input_value"].strip()
                                state["input_active"] = False
                                state["tool_results"].append(f"# input: {val}")
                                pending = state["_pending"]

                                def worker():
                                    try:
                                        dispatch_pending(pending[0], val, state["tool_results"])
                                    except Exception as e:
                                        state["tool_results"].append(f"# error: {e}")
                                    state["tool_done"] = True
                                threading.Thread(target=worker, daemon=True).start()
                            elif event.key == pygame.K_BACKSPACE:
                                state["input_value"] = state["input_value"][:-1]
                            elif event.unicode and event.unicode.isprintable():
                                state["input_value"] += event.unicode
                        else:
                            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                                state["mode"] = "hud"
                            elif event.key == pygame.K_UP:
                                state["scroll"] = max(0, state["scroll"] - 1)
                            elif event.key == pygame.K_DOWN:
                                state["scroll"] = min(max(0, len(state["tool_results"]) - 26),
                                                      state["scroll"] + 1)
                    elif state["mode"] == "utils_menu":
                        if event.key in (pygame.K_ESCAPE, pygame.K_q):
                            state["mode"] = "hud"
                        elif event.key == pygame.K_UP:
                            state["util_sel"] = max(0, state["util_sel"] - 1)
                        elif event.key == pygame.K_DOWN:
                            state["util_sel"] = min(len(UTILITIES) - 1, state["util_sel"] + 1)
                        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            state["util_input"] = ""
                            state["util_output"] = ""
                            state["util_ran"] = False
                            state["mode"] = "util_run"
                    elif state["mode"] == "util_run":
                        if event.key in (pygame.K_ESCAPE, pygame.K_q):
                            state["mode"] = "utils_menu"
                        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            state["util_output"] = run_util(UTILITIES[state["util_sel"]][0],
                                                             state["util_input"])
                            state["util_ran"] = True
                        elif event.key == pygame.K_BACKSPACE:
                            state["util_input"] = state["util_input"][:-1]
                        elif event.unicode and event.unicode.isprintable():
                            state["util_input"] += event.unicode

            if state["mode"] == "tool" and not state["input_active"] and not state["multi_input"]:
                if (state["running_thread"] and not state["running_thread"].is_alive()
                        and not state["tool_done"] and state["_pending"] is None):
                    state["tool_done"] = True

            if state["mode"] == "login":
                draw_login(screen, fonts)
            elif state["mode"] == "hud":
                draw_hud(screen, fonts)
            elif state["mode"] == "settings":
                draw_settings(screen, fonts)
            elif state["mode"] == "api_settings":
                draw_api_settings(screen, fonts)
            elif state["mode"] == "credits":
                draw_credits(screen, fonts)
            elif state["mode"] == "tool":
                draw_tool(screen, fonts, state["tool"])
            elif state["mode"] == "utils_menu":
                draw_utils_menu(screen, fonts)
            elif state["mode"] == "util_run":
                draw_util_run(screen, fonts)

            pygame.display.flip()
            clock.tick(FPS)
    finally:
        pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass