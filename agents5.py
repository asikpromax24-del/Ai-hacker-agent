#!/usr/bin/env python3
"""৫-এজেন্ট স্তর: bot_keyboard.py-র ওপর বসে।
১. একাধিক মডেল (~/.bot_providers.json থেকে, providers.py দিয়ে যোগ করা) /model-এ সাইকেল করে।
২. প্রতিটা কাজ এখন পাঁচটা এজেন্টের মধ্য দিয়ে যায়:
   প্ল্যানার → কোডার (যার ভেতরেই রিসার্চার-টুল ও সাধারণ-কথাবার্তা আছে) → রিভিউয়ার।
   সাধারণ প্রশ্নে প্ল্যানার নিজেই বাকি দুটো বাদ দিয়ে সরাসরি উত্তর দেয়।
সব ফাইল (agent_pro, tg_bot, bot_max, bot_keyboard, agents5) এক ফোল্ডারে থাকতে হবে।"""
import json, time
from pathlib import Path
import bot_keyboard as K
TB, A, M = K.TB, K.A, K.M

# ---------- একাধিক মডেল লোড ----------
PFILE = Path.home() / ".bot_providers.json"
_extra = json.loads(PFILE.read_text()) if PFILE.exists() else []

_base = [{"label": "প্রধান", "url": M.providers[0][0], "model": M.providers[0][1], "key": M.providers[0][2]}]
if len(M.providers) > 1:
    _base.append({"label": "ব্যাকআপ", "url": M.providers[1][0], "model": M.providers[1][1], "key": M.providers[1][2]})
ALL = _base + _extra
LABELS = [p["label"] for p in ALL]
M.providers = [(p["url"], p["model"], p["key"]) for p in ALL]

_original_use = M.use
def use(i):
    _original_use(i)
    TB.send(f"🔀 মডেল: {LABELS[i]} ({A.MODEL})")
M.use = use

# ---------- এজেন্ট কল (মূল সেশনের বাইরে, আলাদা ছোট কথোপকথন) ----------
PLANNER_SYS = (
    "তুমি একজন প্ল্যানার এজেন্ট। ব্যবহারকারীর কাজ আর ফাইল তালিকা দেখে ঠিক করো।\n"
    "এটা যদি নিছক কথাবার্তা/প্রশ্ন হয়, কোনো ফাইল-লেখা বা কমান্ড-চালানোর দরকার না থাকে,\n"
    "তাহলে একেবারে শুধু এটা লেখো: SKIP_PLAN\n"
    "নইলে বাংলায় সর্বোচ্চ ৫টা ছোট ধাপে একটা পরিকল্পনা লেখো (মোট ৬০ শব্দের মধ্যে), আর কিছু না।"
)
REVIEWER_SYS = (
    "তুমি একজন স্বাধীন রিভিউয়ার এজেন্ট। এই কোড তুমি লেখোনি।\n"
    "কাজ, পরিকল্পনা আর এখনকার ফাইল তালিকা দেখে সৎভাবে বলো:\n"
    "আসলেই কাজটা হয়েছে কিনা, কোনো সুস্পষ্ট ভুল বা অযাচাইকৃত দাবি আছে কিনা।\n"
    "সর্বোচ্চ ৩টা ছোট বাংলা বাক্যে উত্তর দাও। ঠিক থাকলে ✅ দিয়ে শুরু করো, সমস্যা থাকলে ⚠️ দিয়ে।"
)

def call_agent(system, user_content):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user_content}]
    choice, usage = M.ask(msgs)
    text = (choice["message"].get("content") or "").strip()
    return text, usage.get("total_tokens", 0)

_original_turn = A.turn

def turn(messages, task):
    TB.send("🧭 প্ল্যানার ভাবছে...")
    try:
        files = A.list_files()
        plan, t1 = call_agent(PLANNER_SYS, f"ফাইল তালিকা:\n{files}\n\nকাজ: {task}")
    except Exception as e:
        TB.send(f"প্ল্যানার ব্যর্থ ({e}), সরাসরি কোডার দিয়ে চেষ্টা করছি।")
        _original_turn(messages, task)
        return

    if plan.upper().startswith("SKIP_PLAN") or len(plan) < 3:
        _original_turn(messages, task)
        return

    TB.send("📋 পরিকল্পনা:\n" + plan + f"\n(প্ল্যানার টোকেন: {t1})")
    enriched = f"{task}\n\n(এই পরিকল্পনা অনুসরণ করো:)\n{plan}"
    _original_turn(messages, enriched)

    TB.send("🔍 রিভিউয়ার যাচাই করছে...")
    try:
        after = A.list_files()
        verdict, t2 = call_agent(REVIEWER_SYS, f"কাজ: {task}\n\nপরিকল্পনা:\n{plan}\n\nএখনকার ফাইল তালিকা:\n{after}")
        TB.send(verdict + f"\n(রিভিউয়ার টোকেন: {t2})")
    except Exception as e:
        TB.send(f"রিভিউয়ার ব্যর্থ: {e}")
base_turn = _original_turn   # পরের স্তর (agents_adv.py) পাইপলাইন বন্ধ-চালু করতে এটা ব্যবহার করে
A.turn = turn

if __name__ == "__main__":
    if len(ALL) > 1:
        TB.send(f"{len(ALL)}টা মডেল লোড হয়েছে: " + ", ".join(LABELS))
    M.refresh_system()
    TB.main()
