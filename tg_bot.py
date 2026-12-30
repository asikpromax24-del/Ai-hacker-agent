#!/usr/bin/env python3
"""Agent Pro-র Telegram বট। agent_pro.py একই ফোল্ডারে থাকতে হবে।
শুধু TELEGRAM_OWNER_ID-র ব্যক্তিগত চ্যাট থেকে কাজ করে।"""
import json, os, sys, time, secrets
import urllib.request, urllib.error
import agent_pro as A

TOKEN = os.environ.pop("TELEGRAM_BOT_TOKEN", "").strip()
OWNER = os.environ.pop("TELEGRAM_OWNER_ID", "").strip()
os.environ.pop("AI_API_KEY", None)   # চালানো কমান্ড যেন কী না পায়
API = os.getenv("TELEGRAM_API_BASE", "https://api.telegram.org")
offset = 0
buffer = []

def tg(method, **data):
    req = urllib.request.Request(f"{API}/bot{TOKEN}/{method}", json.dumps(data).encode(),
                                 {"Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["result"]
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            if e.code in (401, 404):
                sys.exit("Telegram টোকেন ভুল।")
            if e.code == 409:
                sys.exit("এই বটের আরেকটা কপি চলছে। সেটা বন্ধ করুন।")
            if attempt == 3:
                raise RuntimeError(f"Telegram {e.code}: {body[:200]}")
            wait = json.loads(body).get("parameters", {}).get("retry_after", 3) \
                if e.code == 429 else 3
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == 3:
                raise RuntimeError(f"নেটওয়ার্ক: {e}")
            wait = 3
        time.sleep(wait)

def send(text, **extra):
    text = text or "(খালি)"
    parts = [text[i:i + 3900] for i in range(0, len(text), 3900)]
    for i, part in enumerate(parts):
        tg("sendMessage", chat_id=int(OWNER), text=part,
           **(extra if i == len(parts) - 1 else {}))

def flush():
    if buffer:
        text = "\n".join(buffer)
        buffer.clear()
        send(text)

def say(color, text):
    print(text)
    if str(text).startswith("[ধাপ") or "সেকেন্ড পরে" in str(text):
        send(str(text))
    else:
        buffer.append(str(text))

def updates(timeout):
    global offset
    result = tg("getUpdates", offset=offset, timeout=timeout,
                allowed_updates=["message", "callback_query"])
    for u in result:
        offset = u["update_id"] + 1
        yield u

def parse(u):
    """মালিকের হলে (ধরন, লেখা) দেয়, না হলে None।"""
    q = u.get("callback_query")
    if q:
        if str(q["from"]["id"]) != OWNER:
            return None
        tg("answerCallbackQuery", callback_query_id=q["id"])
        return "button", q.get("data", "")
    m = u.get("message") or {}
    if str(m.get("from", {}).get("id")) != OWNER or m.get("chat", {}).get("type") != "private":
        return None
    return "text", (m.get("text") or "").strip()

def confirm(prompt):
    flush()
    nonce = secrets.token_hex(4)
    send(prompt, reply_markup={"inline_keyboard": [[
        {"text": "✅ অনুমতি", "callback_data": "y" + nonce},
        {"text": "❌ না", "callback_data": "n" + nonce}]]})
    end = time.time() + 300
    while time.time() < end:
        answer = None
        for u in updates(20):
            item = parse(u)
            if not item:
                continue
            kind, value = item
            if value == "/stop":
                raise KeyboardInterrupt
            if kind == "button" and value[1:] == nonce:
                answer = value[0] == "y"
            elif kind == "text":
                send("আগে ওপরের বোতামে উত্তর দিন, অথবা /stop লিখুন।")
        if answer is not None:
            return answer
    send("৫ মিনিটে উত্তর আসেনি, তাই বাতিল।")
    return False

HELP = """কাজ লিখে পাঠান।
/new নতুন সেশন
/resume আগের সেশন
/undo শেষ ফাইল-পরিবর্তন ফেরত
/files ফাইল তালিকা
/stop অনুমতি চাওয়ার সময় কাজ বাতিল"""

def handle(text, messages):
    fresh = [{"role": "system", "content": A.SYSTEM}]
    if text in ("/start", "/help"):
        send(HELP)
    elif text == "/new":
        send("নতুন সেশন।"); return fresh
    elif text == "/resume":
        send("লোড হয়েছে।")
        return json.loads(A.SESSION.read_text(encoding="utf-8"))
    elif text == "/undo":
        A.undo()
    elif text == "/files":
        send(A.list_files())
    elif text == "/stop":
        send("কোনো কাজ অনুমতির অপেক্ষায় নেই।")
    else:
        before = list(messages)
        send("কাজ শুরু করছি...")
        try:
            A.turn(messages, text)
        except KeyboardInterrupt:
            send("বাতিল করা হয়েছে।"); return before
        except Exception as e:
            flush(); send(f"থেমে গেছে: {e}"); return before
    return messages

def main():
    if not TOKEN:
        sys.exit("TELEGRAM_BOT_TOKEN সেট করুন।")
    if not OWNER:
        print("বটকে /start পাঠান। আপনার ID এখানে দেখাবে (Ctrl+C দিয়ে বন্ধ করুন)।")
        while True:
            for u in updates(30):
                who = u.get("message", {}).get("from", {})
                print("ID:", who.get("id"), "নাম:", who.get("first_name"))
    if not A.KEY:
        sys.exit("AI_API_KEY সেট করুন।")
    if A.ROOT == A.Path.home().resolve():
        sys.exit("হোম ফোল্ডারে চালাবেন না; আলাদা প্রজেক্ট ফোল্ডারে যান।")
    A.say, A.confirm = say, confirm
    global offset
    old = tg("getUpdates", offset=-1, timeout=0)   # পুরনো মেসেজ বাদ
    if old:
        offset = old[-1]["update_id"] + 1
    messages = [{"role": "system", "content": A.SYSTEM}]
    print("বট চালু। ফোল্ডার:", A.ROOT)
    while True:
        try:
            for u in updates(30):
                item = parse(u)
                if item and item[0] == "text" and item[1]:
                    messages = handle(item[1], messages)
                    flush()
        except KeyboardInterrupt:
            break
        except Exception as e:
            print("সমস্যা:", e)
            buffer.clear()
            time.sleep(5)

if __name__ == "__main__":
    main()
