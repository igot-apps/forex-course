#!/usr/bin/env python3
"""Build the Forex Course Book static site from the course folder.

Usage:  python site/build.py            (outputs to _site/)
Stdlib only, so it runs anywhere (locally and in GitHub Actions).
"""
import html, json, os, re, shutil, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_site")
CFG = json.load(open(os.path.join(ROOT, "site", "config.json"), encoding="utf-8"))
BUILT = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
GH = f"https://github.com/{CFG['github_owner']}/{CFG['github_repo']}"
PARTS = [("free", "Free Course", "01_FREE_COURSE"), ("paid", "Paid Course 🔒", "02_PAID_COURSE")]
FOUNDATION = ["STORY_BIBLE.md", "STRATEGY_RULES.md", "COURSE_PHILOSOPHY.md", "TEACHING_METHODOLOGY.md",
              "VIDEO_TEMPLATE.md", "VISUAL_STYLE.md", "PRODUCTION_RULES.md"]
BADGE = {"N": ("📝", "Narration written"), "D": ("🎥", "Demo — narrate after recording"),
         "X": ("⏳", "Waiting on rules"), "P": ("✅", "Already recorded")}


def read(p):
    return open(p, encoding="utf-8").read()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# ---------------- tiny markdown renderer (headings, lists, tables, quotes, code, inline) ----------------
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    return t


def md(text):
    lines, out, i = text.replace("\r", "").split("\n"), [], 0
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith("```"):
            buf = []; i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>"); i += 1; continue
        m = re.match(r"^(#{1,6})\s+(.*)", l)
        if m:
            n = min(len(m.group(1)) + 1, 6); out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); i += 1; continue
        if l.strip() in ("---", "***"):
            out.append("<hr>"); i += 1; continue
        if l.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]
            if rows:
                h = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
                b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
                out.append(f'<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            continue
        if l.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i][1:].lstrip()); i += 1
            out.append("<blockquote>" + md("\n".join(buf)) + "</blockquote>"); continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", l):
            tag = "ol" if re.match(r"^\s*\d+\.", l) else "ul"; items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                it = re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i])
                it = it.replace("[ ]", "☐", 1).replace("[x]", "☑", 1).replace("[~]", "◐", 1)
                items.append(f"<li>{inline(it)}</li>"); i += 1
            out.append(f"<{tag}>{''.join(items)}</{tag}>"); continue
        if not l.strip():
            i += 1; continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|>|\||```|\s*([-*]|\d+\.)\s)", lines[i]):
            buf.append(lines[i].strip()); i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out)


def paragraphs(text):
    return "\n".join(f"<p>{html.escape(p.strip())}</p>" for p in re.split(r"\n\s*\n", text.strip()) if p.strip())


# ---------------- load course ----------------
def load():
    parts = []
    for key, name, folder in PARTS:
        mods = []
        base = os.path.join(ROOT, folder)
        for m in sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d)) and re.match(r"\d\d_", d)):
            mdir = os.path.join(base, m)
            readme = os.path.join(mdir, "README.md")
            rtext = read(readme) if os.path.exists(readme) else f"# {m}"
            mtitle = rtext.splitlines()[0].lstrip("# ").strip()
            lessons = []
            for ld in sorted(d for d in os.listdir(mdir) if re.match(r"L\d\d_", d) and os.path.isdir(os.path.join(mdir, d))):
                ldir = os.path.join(mdir, ld)
                num = ld[:3]
                title = ld[4:].replace("_", " ").title()
                tm = re.search(rf"^\| {num} \| (.+?) \|", rtext, re.M)
                if tm: title = tm.group(1)
                txt = [f for f in os.listdir(ldir) if f.endswith(".txt") and os.path.getsize(os.path.join(ldir, f)) > 0]
                if txt:
                    kind, src, body = "N", txt[0], read(os.path.join(ldir, txt[0]))
                elif os.path.exists(os.path.join(ldir, "DEMO_PLAN.md")):
                    kind, src = "D", "DEMO_PLAN.md"; body = read(os.path.join(ldir, src))
                elif os.path.exists(os.path.join(ldir, "NARRATION_PENDING.md")):
                    kind, src = "X", "NARRATION_PENDING.md"; body = read(os.path.join(ldir, src))
                else:
                    kind, src, body = "P", None, ""
                if kind in "DX":
                    body = body.split("\n", 1)[1] if "\n" in body else ""
                rel = f"{folder}/{m}/{ld}" + (f"/{src}" if src else "")
                lessons.append(dict(num=num, title=title, kind=kind, body=body, src=rel,
                                    part=key, mod=m, url=f"{key}/{slug(m)}/{slug(ld)}/"))
            mods.append(dict(dir=m, title=mtitle, readme=rtext.split("\n", 1)[1] if "\n" in rtext else "",
                             url=f"{key}/{slug(m)}/", lessons=lessons, part=key, src=f"{folder}/{m}/README.md"))
        parts.append(dict(key=key, name=name, mods=mods))
    return parts


# ---------------- page shell ----------------
CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1f;--mut:#6b6b70;--card:#fff;--line:#e6e3dc;--acc:#0b6e4f;--acc2:#e8f3ee}
@media (prefers-color-scheme:dark){:root{--bg:#121214;--fg:#ececee;--mut:#9a9aa2;--card:#1b1b1f;--line:#2c2c33;--acc:#4fd1a1;--acc2:#16332a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.65 Georgia,'Iowan Old Style',serif}
header,main,footer{max-width:760px;margin:0 auto;padding:0 18px}header{padding-top:18px}
.top{font:600 14px/1.4 system-ui,sans-serif;display:flex;gap:14px;flex-wrap:wrap}.top a{color:var(--mut);text-decoration:none}
h1,h2,h3,h4{font-family:system-ui,sans-serif;line-height:1.25}h1{font-size:1.7em;margin:.6em 0 .2em}
a{color:var(--acc)}.mut{color:var(--mut);font:14px/1.5 system-ui,sans-serif}
.crumb{font:13px system-ui,sans-serif;color:var(--mut)}.crumb a{color:var(--mut)}
.badge{display:inline-block;font:600 12px system-ui,sans-serif;padding:2px 9px;border-radius:99px;background:var(--acc2);color:var(--acc)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:6px 16px;margin:14px 0}
.card h3{margin:.6em 0}.card ol,.card ul{padding-left:0;list-style:none}
.les{display:flex;gap:10px;padding:7px 0;border-top:1px solid var(--line);font:15px/1.4 system-ui,sans-serif}
.les:first-child{border-top:0}.les a{text-decoration:none;color:var(--fg)}.les .n{color:var(--mut);min-width:34px}
.stats{font:14px system-ui,sans-serif;display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}
.stats span{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:4px 10px}
.tbl{overflow-x:auto}table{border-collapse:collapse;font:14px/1.4 system-ui,sans-serif;width:100%}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:var(--card)}
pre{background:var(--card);border:1px solid var(--line);padding:12px;overflow-x:auto;font-size:13px;border-radius:8px}
code{font-size:.88em}blockquote{border-left:3px solid var(--acc);margin:1em 0;padding:.1em 1em;color:var(--mut)}
.narr p{margin:0 0 1em}.note{background:var(--acc2);border-radius:10px;padding:10px 14px;font:15px/1.5 system-ui,sans-serif}
.nav{display:flex;justify-content:space-between;gap:10px;margin:28px 0;font:15px system-ui,sans-serif}
.nav a{flex:1;border:1px solid var(--line);border-radius:10px;padding:10px 12px;text-decoration:none;background:var(--card)}
.nav .r{text-align:right}.edit{display:inline-block;margin-top:8px;font:600 14px system-ui,sans-serif;padding:8px 14px;border-radius:8px;background:var(--acc);color:#fff;text-decoration:none}
.src{font:12px ui-monospace,monospace;color:var(--mut);word-break:break-all}
.player{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0;padding:10px;border:1px solid var(--line);border-radius:12px;background:var(--card);font:14px system-ui,sans-serif;position:sticky;top:0;z-index:5}
.player button{font:600 15px system-ui,sans-serif;padding:8px 14px;border-radius:8px;border:0;background:var(--acc);color:#fff}
.player .st{background:var(--mut)}.player select{font:14px system-ui;max-width:170px}
.speaking{background:var(--acc2);border-radius:6px;box-shadow:0 0 0 4px var(--acc2)}.edit.alt{background:var(--mut)}
footer{margin:40px auto 30px;font:13px system-ui,sans-serif;color:var(--mut);border-top:1px solid var(--line);padding-top:12px}
"""


PLAYER = """<div class="player" hidden><button class="pp" type="button">🔊 Listen</button><button class="st" type="button" hidden>⏹ Stop</button>
<label>Speed <select class="rate"><option>0.8</option><option selected>1</option><option>1.2</option><option>1.5</option></select></label>
<label>Voice <select class="voice"></select></label></div>"""

JS = r"""(function(){
var box=document.querySelector('.player'),area=document.querySelector('.readable');
if(!box||!area||!('speechSynthesis' in window))return;box.hidden=false;
var S=speechSynthesis,pp=box.querySelector('.pp'),st=box.querySelector('.st'),rate=box.querySelector('.rate'),vs=box.querySelector('.voice');
var items=[].slice.call(area.querySelectorAll('p,li,h2,h3,h4')).filter(function(e){return !e.closest('.note')&&e.textContent.trim()});
var i=0,on=false,paused=false;rate.value=localStorage.rate||'1';
function voices(){var v=S.getVoices().filter(function(x){return /^en/i.test(x.lang)});vs.innerHTML='';
v.forEach(function(x){var o=document.createElement('option');o.value=x.name;o.textContent=x.name+' ('+x.lang+')';vs.appendChild(o)});
if(localStorage.voice)vs.value=localStorage.voice}
voices();S.onvoiceschanged=voices;
function mark(){items.forEach(function(e,k){e.classList.toggle('speaking',k===i&&on)})}
function say(){if(i>=items.length){stop();return}var u=new SpeechSynthesisUtterance(items[i].textContent.trim());
u.rate=+rate.value;var v=S.getVoices().filter(function(x){return x.name===vs.value})[0];if(v)u.voice=v;
u.onend=function(){if(on&&!paused){i++;say()}};mark();items[i].scrollIntoView({block:'center',behavior:'smooth'});S.speak(u)}
function stop(){on=false;paused=false;S.cancel();i=0;mark();pp.textContent='🔊 Listen';st.hidden=true}
pp.onclick=function(){if(!on){on=true;st.hidden=false;pp.textContent='⏸ Pause';S.cancel();say()}
else if(!paused){paused=true;S.pause();pp.textContent='▶ Resume'}else{paused=false;S.resume();pp.textContent='⏸ Pause'}};
st.onclick=stop;rate.onchange=function(){localStorage.rate=rate.value;if(on&&!paused){S.cancel();say()}};
vs.onchange=function(){localStorage.voice=vs.value;if(on&&!paused){S.cancel();say()}};
items.forEach(function(e,k){e.addEventListener('dblclick',function(){on=true;paused=false;i=k;st.hidden=false;pp.textContent='⏸ Pause';S.cancel();say()})});
window.addEventListener('beforeunload',function(){S.cancel()});
})();"""


def page(path, title, body, depth):
    r = "../" * depth
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>{html.escape(title)} — Forex Course Book</title><link rel="stylesheet" href="{r}style.css"></head><body>
<header><nav class="top"><a href="{r}">📖 Contents</a><a href="{r}foundation/">Foundation</a><a href="{r}all/">Full course</a><a href="{r}course.md">course.md</a><a href="{GH}">GitHub</a></nav></header>
<main>{body}</main><script src="{r}listen.js" defer></script>
<footer>Last built {BUILT} · <a href="{GH}">Source on GitHub</a></footer></body></html>"""
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(doc)


def edit_link(src):
    if src.endswith("/") or not os.path.splitext(src)[1]:
        return f"{GH}/tree/{CFG['branch']}/{src}"
    return f"{GH}/edit/{CFG['branch']}/{src}"


def lesson_html(l, full=False):
    ico, lab = BADGE[l["kind"]]
    if l["kind"] == "N":
        content = f'<div class="narr">{paragraphs(l["body"])}</div>'
    elif l["kind"] == "D":
        content = '<p class="note">🎥 Demonstration lesson. Record the screen first; narration is written after recording.</p>' + md(l["body"])
    elif l["kind"] == "X":
        content = '<p class="note">⏳ Narration on hold until the rule below is confirmed.</p>' + md(l["body"])
    else:
        content = '<p class="note">✅ Already recorded. The script isn\'t stored as text yet.</p>'
    tag = "h2" if full else "h1"
    player = "" if full or l["kind"] == "P" else PLAYER
    return f'<{tag} id="{l["num"].lower()}">{l["num"]} — {html.escape(l["title"])}</{tag}><span class="badge">{ico} {lab}</span>{player}<div class="readable">{content}</div>'


def build():
    parts = load()
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    open(os.path.join(OUT, "style.css"), "w", encoding="utf-8").write(CSS)
    open(os.path.join(OUT, "listen.js"), "w", encoding="utf-8").write(JS)
    open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    flat = [l for p in parts for m in p["mods"] for l in m["lessons"]]
    counts = {k: sum(1 for l in flat if l["kind"] == k) for k in BADGE}

    # foundation
    fbody = "<h1>Foundation</h1><p class='mut'>The rules every lesson follows.</p>"
    found_md = []
    for f in FOUNDATION:
        p = os.path.join(ROOT, "00_COURSE_FOUNDATION", f)
        if os.path.exists(p):
            t = read(p); found_md.append(t)
            src = f"00_COURSE_FOUNDATION/{f}"
            fbody += f'<div class="card">{md(t)}<p><a class="edit" href="{edit_link(src)}">✏️ Edit {f}</a></p><p class="src">{src}</p></div>'
    page("foundation/index.html", "Foundation", fbody, 1)

    # contents
    stats = "".join(f"<span>{BADGE[k][0]} {counts[k]} {BADGE[k][1].split(' —')[0].lower()}</span>" for k in BADGE)
    body = f"<h1>{html.escape(CFG['title'])}</h1><p class='mut'>{html.escape(CFG['subtitle'])}</p><div class='stats'><span>{len(flat)} lessons</span>{stats}</div>"
    body += '<p class="mut">For ChatGPT: read <a href="all/">/all</a> (whole course on one page) or <a href="course.md">/course.md</a> (plain text).</p>'
    for p in parts:
        body += f"<h2>{p['name']}</h2>"
        for m in p["mods"]:
            items = "".join(f'<li class="les"><span class="n">{l["num"]}</span><a href="{l["url"]}">{BADGE[l["kind"]][0]} {html.escape(l["title"])}</a></li>' for l in m["lessons"])
            body += f'<div class="card"><h3><a href="{m["url"]}">{html.escape(m["title"])}</a></h3><ul>{items}</ul></div>'
    page("index.html", "Contents", body, 0)

    # modules + lessons
    for p in parts:
        for m in p["mods"]:
            links = "".join(f'<li class="les"><span class="n">{l["num"]}</span><a href="{l["url"].split("/")[2]}/">{BADGE[l["kind"]][0]} {html.escape(l["title"])}</a></li>' for l in m["lessons"])
            mb = f'<p class="crumb"><a href="../../">Contents</a> › {p["name"]}</p><h1>{html.escape(m["title"])}</h1><div class="card"><ul>{links}</ul></div>{md(m["readme"])}'
            mdir = m["src"].rsplit("/", 1)[0]
            nxt_num = int(m["lessons"][-1]["num"][1:]) + 1 if m["lessons"] else 0
            newf = f"L{nxt_num:02d}_NEW_LESSON_TITLE/L{nxt_num:02d}_NEW_LESSON_TITLE.txt"
            mb += f'<p><a class="edit" href="{edit_link(m["src"])}">✏️ Edit module README (titles, story beats, table)</a> <a class="edit alt" href="{GH}/new/{CFG["branch"]}/{mdir}?filename={newf}">➕ Add a lesson here</a></p>'
            mb += f'<p class="mut">To add a lesson: tap ➕, rename the folder and file (keep the <code>LXX_NAME/LXX_NAME.txt</code> pattern), paste the narration and commit. Then add a row for it in this module\'s README. Renumbering or moving lessons is easier on the PC.</p><p class="src">{m["src"]}</p>'
            page(m["url"] + "index.html", m["title"], mb, 2)
    for i, l in enumerate(flat):
        m = next(mm for p in parts for mm in p["mods"] if mm["dir"] == l["mod"] and mm["part"] == l["part"])
        pname = dict((k, n) for k, n, _ in PARTS)[l["part"]]
        b = f'<p class="crumb"><a href="../../../">Contents</a> › {pname} › <a href="../">{html.escape(m["title"])}</a></p>' + lesson_html(l)
        b += f'<p><a class="edit" href="{edit_link(l["src"])}">✏️ Edit this lesson on GitHub</a></p><p class="src">{l["src"]}</p>'
        prv = f'<a href="../../../{flat[i-1]["url"]}">← {flat[i-1]["num"]} {html.escape(flat[i-1]["title"])}</a>' if i else "<span></span>"
        nxt = f'<a class="r" href="../../../{flat[i+1]["url"]}">{flat[i+1]["num"]} {html.escape(flat[i+1]["title"])} →</a>' if i + 1 < len(flat) else "<span></span>"
        page(l["url"] + "index.html", f'{l["num"]} {l["title"]}', b + f'<div class="nav">{prv}{nxt}</div>', 3)

    # full-course page + plain text
    allb = "<h1>The Whole Course</h1><p class='mut'>Every lesson in order, on one page.</p>"
    txt = [f"# {CFG['title']}", "", f"Last built {BUILT}. Every lesson in course order.",
           "Legend: 📝 narration written · 🎥 demo (narrate after recording) · ⏳ waiting on rules · ✅ already recorded", "",
           "# PART 0 — FOUNDATION", ""] + found_md
    for p in parts:
        allb += f"<h1>{p['name']}</h1>"; txt += ["", f"# {p['name'].upper()}", ""]
        for m in p["mods"]:
            allb += f"<h2>{html.escape(m['title'])}</h2>"; txt += [f"## {m['title']}", "", m["readme"].strip(), ""]
            for l in m["lessons"]:
                allb += f'<div class="card">{lesson_html(l, True)}<p class="src">{l["src"]}</p></div>'
                ico, lab = BADGE[l["kind"]]
                txt += [f"### {l['num']} — {l['title']}  [{ico} {lab}]", f"Source file: {l['src']}", "",
                        l["body"].strip() if l["body"].strip() else "(Already recorded. The script isn't stored as text yet.)", ""]
    page("all/index.html", "Full course", allb, 1)
    full = "\n".join(txt) + "\n"
    open(os.path.join(OUT, "course.md"), "w", encoding="utf-8").write(full)
    open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8").write(full)
    print(f"Built {len(flat)} lessons -> {OUT}  ({len(full.split())} words in course.md)")


if __name__ == "__main__":
    build()
