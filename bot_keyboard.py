#!/usr/bin/env python3
"""bot_max.py-র ওপর একটা স্তর: ইনলাইন বাটনের বদলে কিবোর্ড বাটন
(মেসেজ বক্সের ওপরে, চ্যাটের ভেতরে নয়)।
তিনটা ফাইল (agent_pro, tg_bot, bot_max, bot_keyboard) এক ফোল্ডারে থাকতে হবে।"""
import time
import bot_max as M
TB = M.TB
A = TB.A

MAIN_KB = {"keyboard": [
    [{"text": "🆕 নতুন সেশন"}, {"text": "♻️ আগের সেশন"}],
    [{"text": "↩️ Undo"}, {"text": "📁 ফাইল"}],
    [{"text": "⚙️ অবস্থা"}, {"text": "🔀 মডেল বদল"}],
    [{"text": "🤖 অটো মোড"}, {"text": "🛑 থামাও"}],
], "resize_keyboard": True, "is_persistent": True}

YES, NO = "✅ অনুমতি", "❌ না"
YN_KB = {"keyboard": [[{"text": YES}, {"text": NO}]],
         "resize_keyboard": True, "one_time_keyboard": True}

BUTTON_MAP = {
    "🆕 নতুন সেশন": "/new", "♻️ আগের সেশন": "/resume", "↩️ Undo": "/undo",
    "📁 ফাইল": "/files", "⚙️ অবস্থা": "/status", "🔀 মডেল বদল": "/model",
    "🛑 থামাও": "/stop",
}

original_send = TB.send
def send(text, **extra):
    extra.setdefault("reply_markup", MAIN_KB)
    original_send(text, **extra)
TB.send = send

def confirm(prompt):
    if prompt == "এই পরিবর্তন করব?" and time.time() < M.auto_until:
        TB.flush()
        return True
    TB.flush()
    TB.send(prompt, reply_markup=YN_KB)
    end = time.time() + 300
    while time.time() < end:
        for u in TB.updates(20):
            item = TB.parse(u)
            if not item:
                continue
            kind, value = item
            if value == "/stop":
                raise KeyboardInterrupt
            if kind == "text" and value == YES:
                return True
            if kind == "text" and value == NO:
                return False
            TB.send("উপরের কিবোর্ড থেকে ✅ বা ❌ চাপুন।", reply_markup=YN_KB)
    TB.send("৫ মিনিটে উত্তর আসেনি, তাই বাতিল।")
    return False
TB.confirm = confirm
A.confirm = confirm

original_parse = TB.parse
def parse(u):
    item = original_parse(u)
    if not item or item[0] != "text":
        return item
    label = item[1]
    if label == "🤖 অটো মোড":
        return "text", "/auto off" if time.time() < M.auto_until else "/auto"
    return ("text", BUTTON_MAP[label]) if label in BUTTON_MAP else item
TB.parse = parse

if __name__ == "__main__":
    M.refresh_system()
    TB.main()
