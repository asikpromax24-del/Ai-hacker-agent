#!/usr/bin/env python3
"""agents5.py-র ওপর: বাড়তি কিবোর্ড বাটন ও কমান্ড।
- 📜 মডেল তালিকা: সব মডেল ও কোনটা এখন সক্রিয় দেখায়
- 🗒️ নোট: মডেলের মনে-রাখা স্থায়ী নোট দেখায়
- 🧠 পাইপলাইন মোড: প্রতি কাজে প্ল্যানার+রিভিউয়ার চালু/বন্ধ (বন্ধ করলে দ্রুত, কম টোকেন)
সব ফাইল (agent_pro, tg_bot, bot_max, bot_keyboard, agents5, agents_adv) এক ফোল্ডারে থাকতে হবে।"""
import agents5 as G
TB, A, M, K = G.TB, G.A, G.M, G.K

STATE = {"pipeline": True}

# ---------- কিবোর্ডে নতুন বাটন ----------
K.MAIN_KB["keyboard"].append([{"text": "📜 মডেল তালিকা"}, {"text": "🗒️ নোট"}])
K.MAIN_KB["keyboard"].append([{"text": "🧠 পাইপলাইন মোড"}])
K.BUTTON_MAP["📜 মডেল তালিকা"] = "/providers"
K.BUTTON_MAP["🗒️ নোট"] = "/notes"

_original_parse = TB.parse
def parse(u):
    item = _original_parse(u)
    if item and item[0] == "text" and item[1] == "🧠 পাইপলাইন মোড":
        return "text", "/pipeline off" if STATE["pipeline"] else "/pipeline on"
    return item
TB.parse = parse

# ---------- পাইপলাইন চালু/বন্ধ ----------
_pipeline_turn = A.turn   # agents5-র প্ল্যানার→কোডার→রিভিউয়ার ভার্সন
def turn(messages, task):
    (_pipeline_turn if STATE["pipeline"] else G.base_turn)(messages, task)
A.turn = turn

HELP = (TB.HELP + "\n/providers মডেল তালিকা\n/notes সেভ করা নোট দেখাও"
        "\n/pipeline on|off ৫-এজেন্ট চালু/বন্ধ\n/auto ১০ মিনিট অটো ফাইল-এডিট"
        "\n/model মডেল বদল\n/status অবস্থা\nফাইলও পাঠাতে পারেন।")

_original_handle = TB.handle
def handle(text, messages):
    if text in ("/start", "/help"):
        TB.send(HELP)
    elif text == "/providers":
        lines = []
        for i, (label, (url, model, _key)) in enumerate(zip(G.LABELS, M.providers)):
            mark = "➡️ " if i == M.current else "   "
            lines.append(f"{mark}{label} — {model}")
        TB.send("মডেলসমূহ:\n" + "\n".join(lines))
    elif text == "/notes":
        TB.send(G.M.MEMORY.read_text(encoding="utf-8") if G.M.MEMORY.exists()
                else "কোনো নোট সেভ করা নেই।")
    elif text == "/pipeline on":
        STATE["pipeline"] = True
        TB.send("৫-এজেন্ট পাইপলাইন চালু: প্রতিটা কাজে প্ল্যান ও রিভিউ হবে।")
    elif text == "/pipeline off":
        STATE["pipeline"] = False
        TB.send("পাইপলাইন বন্ধ: এখন সরাসরি কোডার কাজ করবে (দ্রুত, কম টোকেন)।")
    else:
        return _original_handle(text, messages)
    return messages
TB.handle = handle

if __name__ == "__main__":
    if len(G.ALL) > 1:
        TB.send(f"{len(G.ALL)}টা মডেল লোড হয়েছে: " + ", ".join(G.LABELS))
    M.refresh_system()
    TB.main()
