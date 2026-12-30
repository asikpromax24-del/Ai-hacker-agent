#!/usr/bin/env python3
"""সবশেষ স্তর: টেলিগ্রামে লেখার স্টাইল ঠিক করে (bold, কোড-ব্লক আসল ফরম্যাটে দেখায়,
raw ** ` ``` অক্ষর না দেখিয়ে), আর যেকোনো ভাষার কোড/ফাইল সঠিক extension-সহ বানাতে
মডেলকে স্পষ্ট নির্দেশ দেয়।
সব ফাইল (agent_pro, tg_bot, bot_max, bot_keyboard, agents5, agents_adv, format_tg)
এক ফোল্ডারে থাকতে হবে। agent_pro.py-ও নতুন ভার্সনে বদলে নিতে হবে।"""
import html, re
import agents_adv as ADV
G = ADV.G   # agents5 module (ALL/LABELS এখানে আছে)
TB, A, M, K = ADV.TB, ADV.A, ADV.M, ADV.K

# ---------- মডেলকে সব ভাষা লেখার/ফাইল বানানোর স্পষ্ট নির্দেশ ----------
G.M.BASE_SYSTEM += (
    "\nYou are fluent in every common programming/markup language: Python, JavaScript,"
    " TypeScript, HTML, CSS, Bash, JSON, SQL, PHP, Java, C, C++, Go, Rust and more."
    " When the user asks you to write code or create something (a page, a script, a style),"
    " save it as a real file with the correct extension via write_file (e.g. app.py, index.html,"
    " style.css, script.js) rather than only pasting code in the chat, unless they explicitly"
    " ask to see it inline first. Use clear file names and the standard extension for that language."
)
G.M.refresh_system()

# ---------- হালকা মার্কডাউন → টেলিগ্রাম HTML ----------
FENCE = re.compile(r"```([\w+-]*)\n?(.*?)```", re.S)
BOLD = re.compile(r"\*\*(.+?)\*\*", re.S)
INLINE = re.compile(r"`([^`\n]+)`")
LIMIT = 3500

def esc(t):
    return html.escape(t, quote=False)

def render_text(t):
    t = esc(t)
    t = BOLD.sub(lambda m: "<b>" + m.group(1) + "</b>", t)
    t = INLINE.sub(lambda m: "<code>" + m.group(1) + "</code>", t)
    return t

def render_code(lang, code):
    cls = f' class="language-{lang}"' if lang and lang.isalnum() else ""
    return f"<pre><code{cls}>{esc(code)}</code></pre>"

def pieces(text):
    out, pos = [], 0
    for m in FENCE.finditer(text):
        if m.start() > pos:
            out.append(("text", text[pos:m.start()]))
        out.append(("code", m.group(1), m.group(2).rstrip("\n")))
        pos = m.end()
    if pos < len(text):
        out.append(("text", text[pos:]))
    return out

def to_html_chunks(text):
    blocks = []
    for kind, *rest in pieces(text):
        if kind == "text":
            blocks.append(render_text(rest[0]))
        else:
            lang, code = rest
            step = LIMIT - 80
            parts = [code[i:i + step] for i in range(0, len(code), step)] or [""]
            blocks += [render_code(lang, part) for part in parts]
    chunks, cur = [], ""
    for b in blocks:
        if len(b) > LIMIT:          # অস্বাভাবিক লম্বা একটাই টুকরা
            if cur:
                chunks.append(cur); cur = ""
            chunks.append(b)
            continue
        if len(cur) + len(b) > LIMIT:
            chunks.append(cur)
            cur = b
        else:
            cur += b
    if cur:
        chunks.append(cur)
    return chunks or ["(খালি)"]

def send(text, **extra):
    extra.setdefault("reply_markup", K.MAIN_KB)
    chunks = to_html_chunks(text or "(খালি)")
    for i, chunk in enumerate(chunks):
        kwargs = {"parse_mode": "HTML"}
        if i == len(chunks) - 1:
            kwargs.update(extra)
        TB.tg("sendMessage", chat_id=int(TB.OWNER), text=chunk, **kwargs)
TB.send = send

if __name__ == "__main__":
    if len(G.ALL) > 1:
        TB.send(f"{len(G.ALL)}টা মডেল লোড হয়েছে: " + ", ".join(G.LABELS))
    TB.main()
