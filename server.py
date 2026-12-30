#!/usr/bin/env python3
"""Render-এ বট চালানোর ফাইল।"""
import os, signal, subprocess, sys, threading, time, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

need = ["TELEGRAM_BOT_TOKEN", "TELEGRAM_OWNER_ID", "AI_API_KEY", "AI_BASE_URL", "AI_MODEL"]
missing = [k for k in need if not os.getenv(k, "").strip()]
if missing:
    sys.exit("Environment-এ দিন: " + ", ".join(missing))

extra = os.environ.pop("PROVIDERS_JSON", "").strip()
if extra:
    f = Path.home() / ".bot_providers.json"
    f.write_text(extra)
    f.chmod(0o600)

APP = Path(__file__).resolve().parent
WORK = Path(os.getenv("WORKSPACE", Path.home() / "workspace"))
WORK.mkdir(parents=True, exist_ok=True)
os.chdir(WORK)                    # agent_pro import-এর আগে হতে হবে
sys.path.insert(0, str(APP))

class Health(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()
    def do_GET(self):
        self.do_HEAD()
        self.wfile.write(b"ok")
    def log_message(self, *a):
        pass

web = ThreadingHTTPServer(("0.0.0.0", int(os.getenv("PORT", "10000"))), Health)
threading.Thread(target=web.serve_forever, daemon=True).start()

import format_tg as F
TB, A, M = F.TB, F.A, F.M
M.BASE_SYSTEM = M.BASE_SYSTEM.replace("running in Termux (Android)",
                                      "running in a Linux Docker container on Render")
M.refresh_system()

def shell(cmd):
    """মালিকের নিজের লেখা কমান্ড সরাসরি চালায় (মডেল ছাড়া)।"""
    env = {k: v for k, v in os.environ.items() if k != "PROVIDERS_JSON"}
    p = subprocess.Popen(cmd, shell=True, cwd=WORK, env=env, text=True, errors="replace",
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=300)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
        out += "\n[৫ মিনিট পার হওয়ায় বন্ধ]"
    TB.send(f"```\n{out[-10000:] or '(আউটপুট নেই)'}\n```\nExit: {p.returncode}")

def backup():
    z = WORK / "backup.zip"
    files = [p for p in A.walk() if p != z]
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as out:
        for p in files:
            out.write(p, p.relative_to(WORK))
    result = M.send_file("backup.zip")
    if result != "Sent to user.":
        TB.send(result)

# ---------- ফুল অটো: ১০ মিনিট কমান্ডেও অনুমতি চাইবে না ----------
import re
full_until = 0
last_cmd = ""
RISKY = re.compile(r"\b(rm|rmdir|dd|mkfs|shred|kill|pkill|killall|curl|wget|nc|ssh|scp|env|printenv)\b"
                   r"|/proc|environ|getenv|git\s+push|_KEY|TOKEN", re.I)

_run = A.FUNCS["run_command"]
def run_command(command, timeout=120):
    global last_cmd
    last_cmd = command
    return _run(command, timeout)
A.FUNCS["run_command"] = run_command

_fetch = A.FUNCS["fetch_url"]
def fetch_url(url):
    global full_until
    full_until = 0      # ওয়েবের লেখা মডেলকে ভুল পথে নিতে পারে
    return _fetch(url)
A.FUNCS["fetch_url"] = fetch_url

_confirm = TB.confirm
def confirm(prompt):
    if time.time() < full_until:
        if prompt == "এই পরিবর্তন করব?" or (prompt == "চালাব?" and not RISKY.search(last_cmd)):
            TB.flush()
            return True
    return _confirm(prompt)
TB.confirm = A.confirm = confirm

_handle = TB.handle
def handle(text, messages):
    global full_until
    if text == "/auto full":
        full_until = time.time() + 600
        TB.send("ফুল অটো ১০ মিনিট চালু। ঝুঁকিপূর্ণ মনে হলে তবুও অনুমতি চাইব। বন্ধ: /auto off")
        return messages
    if text == "/auto off":
        full_until = 0
    if text.startswith("/sh "):
        shell(text[4:])
    elif text == "/backup":
        backup()
    else:
        messages = _handle(text, messages)
        if text in ("/start", "/help"):
            TB.send("/sh কমান্ড : সরাসরি চালান\n/backup সব ফাইল zip করে নিন\n/auto full ১০ মিনিট কমান্ডেও অনুমতি লাগবে না")
    return messages
TB.handle = handle

while True:
    try:
        TB.main()
        break
    except (SystemExit, Exception) as e:   # নতুন deploy-এর সময় 409 হলে আবার চেষ্টা
        print("আবার চেষ্টা:", e, flush=True)
        time.sleep(15)
