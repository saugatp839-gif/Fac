#!/usr/bin/env python3
# Python conversion of bot2.php
# Install: pip install requests
import os
import re
import sys
import json
import time
import math
import signal
import random
import hashlib
import secrets
import base64
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from urllib.parse import urlencode
import requests

# -------------------- SETTINGS --------------------
HOST = "https://earncryptowrs.in"
UA = ("Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/137.0.0.0 Mobile Safari/537.36")
COINS = ['ltc','doge','eth','ton','zec','trx','usdt','fey','bnb','sol',
         'dgb','dash','bch','trump','pepe','xrp','pol','ada','xlm','usdc','xmr']
CD_MIN = 11
CD_MAX = 11
POW_BITS = 12
PAGE_HOLD = 3.6

# Terminal colors
RED = "\033[38;5;203m"; GRN = "\033[38;5;82m"; YEL = "\033[38;5;220m"
BLU = "\033[38;5;75m"; MAG = "\033[38;5;141m"; CYN = "\033[38;5;51m"
WHT = "\033[38;5;252m"; ABU = "\033[38;5;244m"; ORG = "\033[38;5;214m"
RST = "\033[0m"; CLR = "\r\033[2K"
SPIN = ['⣾⣽','⣽⣻','⣻⢿','⢿⡿','⡿⣟','⣟⣯','⣯⣷','⣷⣾']
SPIN1 = ['▁⣾','▂⣽','▃⣻','▄⢿','▅⡿','▆⣟','⣇⣯','█⣷','▇⣾','▆⣽','▅⣻','▄⢿','▃⡿','▂⣟','▁⣯']
DOTS = ['▪','▪▪','▪▪▪','▪▪▪▪']
SYM = ['🌘','🌗','🌖','🌕','🌔','🌓','🌒','🌑']

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
COOKIE_PATH = BASE_DIR / "cookie.txt"
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
})
SESSION.cookies.clear()
STOP = False
CFG = {"email": ""}
_KA_T = 0
_LF = 0
_N = ""

def ts():
    return datetime.now().strftime("%H:%M:%S")

def fmt(n, d=8):
    try:
        return f"{float(n):.{d}f}".rstrip("0").rstrip(".") or "0"
    except (ValueError, TypeError):
        return "0"

def clear_screen():
    print("\033[2J\033[3J\033[H", end="", flush=True)

def logline(msg, tag="i"):
    icons = {"i": CYN+"»"+RST, "ok": GRN+"✓"+RST, "er": RED+"✗"+RST,
             "wr": RED+"⚠"+RST, "in": BLU+"●"+RST, "or": ORG+"●"+RST,
             "dbg": MAG+"⚙"+RST}
    col = RED if tag in ("er", "wr") else WHT
    print(f"{CLR}{WHT}[{ts()}]{RST} {icons.get(tag, icons['i'])} {col}{msg}{RST}")

def stopped():
    return STOP

def on_ctrl_c(signum, frame):
    global STOP
    if not STOP:
        STOP = True
        print(CLR, end="", flush=True)
    else:
        raise SystemExit(0)

def stop_init():
    signal.signal(signal.SIGINT, on_ctrl_c)

def prompt(q):
    try:
        return input(q).strip()
    except EOFError:
        print(f"{CLR}{RED}Input tidak tersedia. Jalankan langsung di terminal.{RST}")
        raise SystemExit(1)

def spin(label, secs, mode="countdown"):
    secs = int(math.ceil(float(secs)))
    if secs <= 0:
        return
    start = time.monotonic()
    i = 0
    while not stopped():
        elapsed = int(time.monotonic() - start)
        left = secs - elapsed
        if left <= 0:
            break
        disp = left if mode == "countdown" else elapsed
        mm, ss = divmod(disp, 60)
        pct = (round((secs-left)/max(1, secs)*100) if mode == "countdown"
               else min(100, round(elapsed/max(1, secs)*100)))
        c1, c2 = random.randint(1, 7), random.randint(1, 7)
        dot = DOTS[elapsed % 4]
        line = (f"{CLR} \033[1;3{c1}m {SPIN[i%8]}\033[1;37m {label} "
                f"\033[1;31m{mm:02d}:{ss:02d}\033[1;3{c2}m "
                f"{SYM[i%8]} {SPIN1[i%15]}\033[1;37m {pct}%"
                f"\033[1;33m {dot}{RST}")
        print(line, end="", flush=True)
        i += 1
        time.sleep(0.1)
    print(CLR, end="", flush=True)

def spin_wait(label, secs):
    spin(label, secs, "countdown")

def req(url, options=None):
    options = options or {}
    headers = {"Referer": options.get("referer", HOST + "/")}
    last_info = {"code": 0, "url": url, "err": "", "final": url}
    for attempt in range(1, 4):
        try:
            kwargs = {
                "headers": headers,
                "timeout": (20, options.get("timeout", 45)),
                "allow_redirects": bool(options.get("follow", False)),
            }
            if "post" in options:
                response = SESSION.post(url, data=options["post"], **kwargs)
            else:
                response = SESSION.get(url, **kwargs)
            last_info = {"code": response.status_code,
                         "final": response.url, "err": ""}
            return response.text, last_info
        except requests.RequestException as exc:
            last_info = {"code": 0, "final": url, "err": str(exc)}
            if attempt < 3:
                logline(f"Retry {attempt}/3 ({exc})", "dbg")
                time.sleep(0.5)
    return "", last_info

def nap(secs):
    end = time.monotonic() + float(secs)
    while time.monotonic() < end:
        if stopped():
            return
        time.sleep(min(0.25, max(0, end-time.monotonic())))

def load_cfg():
    if not CONFIG_PATH.exists():
        return {"email": ""}
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"email": ""}
        data.setdefault("email", "")
        return data
    except (OSError, json.JSONDecodeError):
        return {"email": ""}

def save_cfg(patch):
    cur = load_cfg()
    for key, value in patch.items():
        if value != "":
            cur[key] = value
    CONFIG_PATH.write_text(json.dumps(cur, indent=4), encoding="utf-8")
    return cur

def dv():
    data = {
        "v":1,"wd":0,"tz":"Asia/Jakarta","tzo":-420,"lg":"en-US,en",
        "pf":"Linux armv8l","mob":1,"udp":"Android","hc":8,"dm":8,
        "mtp":5,"sw":412,"sh":915,"aw":412,"ah":839,"cd":24,"dpr":2.625,
        "ow":412,"oh":915,"iw":412,"ih":823,"glv":"Qualcomm",
        "glr":"Adreno (TM) 730","glp":"16384x16384|16384|16384x16384|16|16|1x1",
        "gl":1,"glc":0,"cv":"1a2b3c4d","fo":"11101001101010110010",
        "pl":0,"pdf":1,"cr":1,"ptr":"c","hv":0,"cookie":1,
        "au":"0.000123","t":round(time.time()*1000)
    }
    return base64.b64encode(json.dumps(data, separators=(",", ":")).encode()).decode()

def logged_in():
    body, info = req(HOST + "/app/dashboard", {"timeout":40})
    return (info["code"] == 200 and "/app/wallet" in body
            and 'id="loginForm"' not in body)

def login_site():
    global CFG
    if not CFG.get("email"):
        return False
    logline("Login", "dbg")
    for attempt in range(1, 4):
        if stopped():
            break
        body, info = req(HOST + "/", {"timeout":40, "referer":HOST+"/"})
        if info["code"] != 200:
            logline(f"Home HTTP {info['code']}", "wr")
            spin_wait("Waiting...", 5)
            continue
        csrf = re.search(r'name="csrf_test_name" value="([^"]+)"', body)
        nonce = re.search(r'name="reg_nonce" value="([^"]+)"', body)
        if not csrf or not nonce:
            logline("Token login tidak ketemu", "wr")
            spin_wait("Waiting...", 5)
            continue
        post = {
            "csrf_test_name":csrf.group(1), "reg_nonce":nonce.group(1),
            "website_url":"", "uid":secrets.token_hex(16), "dv":dv(),
            "private_ip":"", "wallet":CFG["email"]
        }
        result, li = req(HOST+"/app/auth/validation",
                         {"post":post,"follow":True,"timeout":50,"referer":HOST+"/"})
        if 'id="loginForm"' not in result and "/app/wallet" in result:
            return True
        failed = re.search(r"Failed!|Access denied|Invalid", result, re.I)
        if failed:
            logline("Login ditolak — "+failed.group(0), "wr")
            nap(30)
            continue
        logline(f"Login gagal (HTTP {li['code']})", "wr")
        spin_wait("Waiting...", 5)
    return False

def ensure_login():
    global _KA_T, _LF, CFG
    CFG = CFG or load_cfg()
    if logged_in():
        _KA_T = time.time()
        return True
    if login_site():
        logline("Session ready.", "ok")
        _LF = 0
        _KA_T = time.time()
        return True
    _LF += 1
    if _LF >= 3:
        logline(f"Login gagal {_LF}x — cek email", "wr")
        try:
            COOKIE_PATH.unlink()
        except OSError:
            pass
        _LF = 0
        ask_email()
        clear_screen()
    return False

def keep_alive(force=False):
    global _KA_T
    now = time.time()
    if not force and now - _KA_T < 240:
        return True
    if logged_in():
        _KA_T = now
        return True
    return ensure_login()

def rnd():
    return secrets.token_hex(6)[:10]

def abs_beacon(url, name, ref):
    body, _ = req(url + f"?n={_N}&v={name}&r={rnd()}",
                  {"referer":ref,"timeout":30})
    match = re.search(r'window\.'+re.escape(name)+r'\s*=\s*"([a-f0-9]{8})"', body)
    return match.group(1) if match else ""

def abs_clean(page, ref):
    global _N
    match = re.search(r"var C=(\{.*?\}),bad=false", page, re.S)
    if not match:
        return False
    try:
        config = json.loads(match.group(1))
    except json.JSONDecodeError:
        return False
    if not config.get("b") or not config.get("q"):
        return False
    _N = str(config.get("n", ""))
    tokens = [abs_beacon(x[1], x[2], ref) for x in config["b"]]
    if any(token == "" for token in tokens):
        return False
    url = config["q"][1] + f"?n={config['n']}&c=1&k={''.join(tokens)}&v={config['q'][2]}&r={rnd()}"
    body, _ = req(url, {"referer":ref,"timeout":30})
    return "=1;" in body

def pow_find(key, bits=POW_BITS):
    full, rest = bits >> 3, bits & 7
    n = 0
    while not stopped():
        for i in range(400):
            digest = hashlib.sha256(f"{key}:{n+i}".encode()).digest()
            if any(digest[:full]):
                continue
            if rest and (digest[full] >> (8-rest)) != 0:
                continue
            return str(n+i)
        n += 400
    return ""

def wait_of(page):
    match = re.search(r"<small>Wait time</small><strong>(.*?)</strong>", page, re.S)
    if match:
        raw = re.sub(r"<[^>]+>", "", match.group(1)).strip()
        if "Ready" in raw:
            return {"cd":0, "raw":raw}
        minute = re.search(r'id="minute"[^>]*>(\d+)</', page)
        second = re.search(r'id="second"[^>]*>(\d+)</', page)
        if minute and second:
            return {"cd":int(minute.group(1))*60+int(second.group(1)), "raw":raw}
        if raw:
            return {"cd":None, "raw":raw}
    return {"cd":None, "raw":"?"}

def page_text(page):
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.I|re.S)
    page = re.sub(r"<[^>]*>", " ", page)
    return re.sub(r"\s+", " ", page).strip()

def hero_text(page):
    match = re.search(r'<div class="fz-hero">(.*?)<div class="row">', page, re.S)
    return page_text(match.group(1)) if match else ""

def coin_page(coin):
    body, info = req(HOST+"/earn/"+coin,
                     {"timeout":45,"referer":HOST+"/app/dashboard"})
    if info["code"] != 200:
        return {"st":"err","msg":f"HTTP {info['code']}"}
    if 'id="loginForm"' in body or "/app/wallet" not in body:
        return {"st":"auth"}
    upper = coin.upper()
    out = {"st":"ok","html":body,"coin":coin}
    m = re.search(r'name="csrf_test_name"[^>]*value="([^"]+)"', body)
    out["csrf"] = m.group(1) if m else ""
    inp = re.search(r'<input[^>]*data-ct="1"[^>]*>', body, re.I)
    if inp:
        name = re.search(r'name="([^"]+)"', inp.group(0))
        value = re.search(r'value="([^"]*)"', inp.group(0))
        out["ctname"] = name.group(1) if name else ""
        out["ctval"] = value.group(1) if value else ""
    else:
        out["ctname"], out["ctval"] = "", ""
    m = re.search(r'Claim ([\d.]+) '+re.escape(upper), body, re.I)
    out["reward"] = m.group(1) if m else ""
    m = re.search(r'Your '+re.escape(upper)+r' balance</span><b>([\d.]+)</i', body, re.I)
    out["balance"] = m.group(1) if m else ""
    wait = wait_of(body)
    out["cd"], out["wait"] = wait["cd"], wait["raw"]
    out["text"] = hero_text(body)
    return out

def is_limit_text(text):
    return bool(re.search(r"daily limit|limit reached|reached (the )?limit|limit for today|come back tomorrow|maximum|exceeded|not allowed today|batas", text, re.I))

def claim_coin(coin):
    started = time.monotonic()
    state = coin_page(coin)
    if not state:
        return {"st":"err","msg":"page gagal"}
    if state["st"] == "auth":
        return {"st":"auth"}
    if state["cd"] is not None and state["cd"] > 0:
        return {"st":"cd","secs":state["cd"]}
    if state["cd"] is None:
        return {"st":"cd","secs":10}
    if state["ctval"] == "":
        text = state["text"]
        if is_limit_text(text):
            return {"st":"limit","msg":text}
        return {"st":"err","msg":"token claim tidak ketemu"}
    if not abs_clean(state["html"], HOST+"/earn/"+coin):
        return {"st":"err","msg":"anti-adblock gagal"}
    proof = pow_find(state["ctval"])
    if proof == "":
        return {"st":"err","msg":"pow batal"}
    remaining = PAGE_HOLD - (time.monotonic()-started)
    if remaining > 0:
        time.sleep(remaining)
    post = {
        "csrf_test_name":state["csrf"], state["ctname"]:state["ctval"],
        "fz_v":"", "hx":str(random.randint(3,9)), "pw":proof
    }
    body, info = req(HOST+"/earn/"+coin+"/go",
                     {"post":post,"follow":True,"timeout":50,
                      "referer":HOST+"/earn/"+coin})
    if info["code"] == 0:
        return {"st":"err","msg":"koneksi putus"}
    wait = wait_of(body)
    upper = coin.upper()
    m = re.search(r'Your '+re.escape(upper)+r' balance</span><b>([\d.]+)</i', body, re.I)
    balance = m.group(1) if m else ""
    if wait["cd"] is not None and wait["cd"] > 0:
        return {"st":"ok","amt":state["reward"],"balance":balance,"cd":wait["cd"]}
    text = hero_text(body)
    if not text or "Faucet" not in text:
        text = page_text(body)
    if is_limit_text(text):
        return {"st":"limit","msg":hero_text(body) or text}
    return {"st":"fail","msg":text[:90] + ("…" if len(text)>90 else "")}

def total_balance():
    body, info = req(HOST+"/app/wallet",
                     {"timeout":40,"referer":HOST+"/app/dashboard"})
    if info["code"] != 200:
        return None
    match = re.search(r"Your balance[^$]*\$([\d.]+)", body)
    return match.group(1) if match else None

def jitter():
    return random.randint(CD_MIN, CD_MAX)

def claim_until_limit(coin):
    count = fails = 0
    while not stopped():
        result = claim_coin(coin)
        status = result.get("st", "err")
        if status == "ok":
            amount = fmt(result.get("amt", ""))
            print(f"{CLR}{WHT}[{ts()}]{RST} {GRN}✓ +{amount} {coin.upper()} claimed{RST}")
            if result.get("balance"):
                print(f"{CLR}{WHT}[{ts()}]{RST} {ORG}● {YEL}New Balance: {CYN}{fmt(result['balance'])} {coin.upper()}{RST}")
            count += 1
            fails = 0
            wait = jitter()
            if int(result.get("cd", 0)) > wait:
                wait = int(result["cd"]) + 2
            spin_wait("Waiting...", wait)
            continue
        if status == "cd":
            spin_wait("Waiting...", max(1, int(result.get("secs", 10)))+1)
            continue
        if status == "limit":
            return {"limit":True,"n":count,"msg":result.get("msg","")}
        if status == "auth":
            logline("Sesi habis — login ulang", "wr")
            global _KA_T
            _KA_T = 0
            if not ensure_login():
                return {"limit":False,"n":count,"msg":"auth","auth":True}
            continue
        fails += 1
        logline(f"{coin.upper()} gagal — {result.get('msg','?')}", "wr")
        if fails >= 5:
            return {"limit":True,"n":count,"msg":result.get("msg","")}
        spin_wait("Waiting...", 30*fails)
    return {"limit":False,"n":count,"msg":"stop"}

def select_coins():
    print(f"\n{CYN}╔════════════ SELECT COINS ════════════╗{RST}")
    for index, coin in enumerate(COINS, 1):
        print(f"  {MAG}{index:02d}{RST}  {WHT}{coin.upper()}{RST}")
    print(f"  {GRN}00{RST}  {GRN}ALL COINS{RST}")
    while True:
        raw = prompt(f"\n{YEL}Choose coin numbers (example: 1,3,5): {RST}")
        if not raw:
            logline("Please select at least one coin.", "wr")
            continue
        parts = [part.strip() for part in raw.split(",")]
        if "0" in parts or "00" in parts:
            return COINS[:]
        selected = []
        valid = True
        for part in parts:
            if not part.isdigit() or not 1 <= int(part) <= len(COINS):
                valid = False
                break
            coin = COINS[int(part)-1]
            if coin not in selected:
                selected.append(coin)
        if valid and selected:
            return selected
        logline("Invalid selection. Enter numbers from the list, separated by commas.", "wr")

def run_all(selected):
    total = 0
    last = ""
    for index, coin in enumerate(selected, 1):
        if stopped():
            return {"stop":True,"total":total}
        logline(f"Faucet {coin.upper()} ({index}/{len(selected)})")
        result = claim_until_limit(coin)
        total += result["n"]
        if result.get("auth"):
            return {"auth":True,"total":total}
        if not result.get("limit"):
            return {"stop":True,"total":total}
        last = result.get("msg", "")
        suffix = f" setelah {result['n']} claim" if result["n"] > 0 else ""
        logline(f"{coin.upper()} limit{suffix} — lanjut coin lain", "wr")
    return {"done":True,"total":total,"msg":last}

def ask_email(tries=3):
    global CFG
    for _ in range(tries):
        email = prompt(f"{CLR}{WHT}Email : {RST}")
        if not email:
            logline("Email kosong", "wr")
            continue
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            logline("Format email salah", "wr")
            continue
        save_cfg({"email":email})
        CFG = load_cfg()
        return email
    return ""

def get_config_flow():
    config = load_cfg()
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", str(config.get("email",""))):
        return config
    clear_screen()
    print()
    ask_email()
    time.sleep(1)
    clear_screen()
    return load_cfg()

def other_bot_instance():
    # Portable best-effort duplicate check for Linux/Termux.
    if not Path("/proc").exists():
        return []
    found = []
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            pid = int(proc.name)
            if pid == os.getpid():
                continue
            cmdline = (proc/"cmdline").read_bytes().decode(errors="ignore").split("\0")
            if any(Path(arg).name == Path(__file__).name for arg in cmdline if arg):
                cwd = os.readlink(proc/"cwd")
                if Path(cwd).resolve() == BASE_DIR:
                    found.append(pid)
        except (OSError, ValueError, PermissionError):
            continue
    return found

def preflight():
    if not BASE_DIR.exists() or not os.access(BASE_DIR, os.W_OK):
        print(f"\n{RED}Folder tidak bisa ditulis: {BASE_DIR}{RST}")
        return False
    try:
        import requests  # noqa
    except ImportError:
        print(f"\n{RED}Modul requests belum terpasang.{RST}")
        print("Install: pip install requests")
        return False
    return True

def main():
    global CFG
    stop_init()
    if not preflight():
        raise SystemExit(1)
    other = other_bot_instance()
    if other:
        clear_screen()
        print(f"  {YEL}!{RST} {WHT}Bot lain masih jalan di folder ini{RST}\n")
        print(f"  {ABU}PID : {RST}{YEL}{', '.join(map(str, other))}{RST}\n")
        print(f"  {ABU}Tutup dulu jendela bot yang lama (Ctrl+C), baru run lagi.{RST}\n")
        raise SystemExit(1)
    clear_screen()
    CFG = get_config_flow()
    selected = select_coins()
    logline("Selected: "+", ".join(c.upper() for c in selected), "ok")
    while not ensure_login():
        if stopped():
            print()
            return
        spin_wait("Waiting...", 10)
    balance = total_balance()
    if balance is not None:
        print(f"{CLR}{WHT}[{ts()}]{RST} {ORG}● {YEL}Balance: {CYN}{fmt(balance)} USD{RST}\n")
    while True:
        if stopped():
            print()
            return
        result = run_all(selected)
        if stopped():
            print()
            return
        if not keep_alive():
            logline("Sesi mati — login ulang", "wr")
            if not ensure_login():
                try:
                    COOKIE_PATH.unlink()
                except OSError:
                    pass
                ask_email()
                clear_screen()
            continue
        if result.get("auth"):
            continue
        if result.get("done"):
            message = str(result.get("msg","")).strip()
            logline("Semua coin limit — stop"+(" — "+message if message else ""), "wr")
            print()
            return
        break

if __name__ == "__main__":
    main()
