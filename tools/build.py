#!/usr/bin/env python3
"""Build the static learning site from content/ into site/.

    pip install markdown-it-py pyyaml      (Ubuntu: sudo apt install python3-markdown-it python3-yaml)
    python3 tools/build.py

Everything the web server needs ends up in site/. Videos are rendered separately
(tools/render_videos.py) into site/videos/ and are embedded here when present.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

import yaml
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "site"
ASSETS_SRC = ROOT / "assets"

sys.path.insert(0, str(ROOT / "tools"))
try:
    from videos import VIDEOS, transcript  # noqa: E402
except Exception:  # videos are optional for the build
    VIDEOS, transcript = [], lambda v: []

SITE = yaml.safe_load((CONTENT / "site.yaml").read_text())
CHEATSHEET = yaml.safe_load((CONTENT / "cheatsheet.yaml").read_text())
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S | re.M)
QUIZ_RE = re.compile(r"```quiz\s*\n(.*?)\n```", re.S)
esc = html.escape
MD = MarkdownIt("commonmark", {"typographer": True}).enable(["table", "strikethrough", "replacements", "smartquotes"])


# ---------------------------------------------------------------- parsing

def split_front_matter(text: str) -> list[tuple[dict, str]]:
    """A file holds one or more blocks, each starting with a --- front matter --- header."""
    items, matches = [], list(FM_RE.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        items.append((yaml.safe_load(quote_plain_values(m.group(1))), text[m.end():end].strip() + "\n"))
    return items


def quote_plain_values(fm: str) -> str:
    """Let titles and summaries contain colons without YAML quoting."""
    out = []
    for line in fm.splitlines():
        m = re.match(r"^(\w+):\s+(.*)$", line)
        if m and not m.group(2).startswith(("[", '"', "'", "{")) and ": " in m.group(2):
            line = f"{m.group(1)}: " + json.dumps(m.group(2))
        out.append(line)
    return "\n".join(out)


def parse_quiz(block: str) -> list[dict]:
    questions, q = [], None
    for raw in block.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        tag, rest = line[:2], line[2:].strip()
        if tag == "? ":
            q = {"q": rest, "options": [], "answer": None, "why": ""}
            questions.append(q)
        elif tag in ("- ", "* ") and q is not None:
            if tag == "* ":
                q["answer"] = len(q["options"])
            q["options"].append(rest)
        elif tag == "> " and q is not None:
            q["why"] = (q["why"] + " " + rest).strip()
        else:
            raise ValueError(f"Unrecognised quiz line: {line!r}")
    for q in questions:
        if q["answer"] is None or len(q["options"]) < 2:
            raise ValueError(f"Quiz question needs options and one * answer: {q['q']!r}")
    return questions


def inline_md(text: str) -> str:
    """Markdown for a single line (quiz text): bold, italics, code."""
    return MD.renderInline(text)


def quiz_html(questions: list[dict], qid: str) -> str:
    parts = [f'<div class="quiz" data-quiz="{qid}" data-total="{len(questions)}">']
    for i, q in enumerate(questions):
        name = f"{qid}-q{i + 1}"
        parts.append(f'<fieldset class="q" data-answer="{q["answer"]}">')
        parts.append(f'<legend><span class="q-num">Question {i + 1} of {len(questions)}</span>{inline_md(q["q"])}</legend>')
        for j, opt in enumerate(q["options"]):
            parts.append(
                f'<label class="opt"><input type="radio" name="{name}" value="{j}"><span>{inline_md(opt)}</span></label>'
            )
        parts.append(f'<p class="why" hidden><strong class="verdict"></strong> {inline_md(q["why"])}</p>')
        parts.append("</fieldset>")
    parts.append('<p class="quiz-score" aria-live="polite"></p>')
    parts.append('<button type="button" class="btn quiet quiz-reset" hidden>Try the questions again</button>')
    parts.append("</div>")
    return "\n".join(parts)


def render_md(body: str, qid: str) -> tuple[str, int]:
    quizzes: list[str] = []

    def stash(m):
        quizzes.append(quiz_html(parse_quiz(m.group(1)), qid))
        return f"\n\nQUIZPLACEHOLDER{len(quizzes) - 1}\n\n"

    body = QUIZ_RE.sub(stash, body)
    out = MD.render(body)
    out = re.sub(r"<h([23])>(.*?)</h\1>",
                 lambda m: f'<h{m.group(1)} id="{re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", m.group(2)).lower()).strip("-")}">{m.group(2)}</h{m.group(1)}>',
                 out)
    for i, qh in enumerate(quizzes):
        out = out.replace(f"<p>QUIZPLACEHOLDER{i}</p>", qh)
    out = re.sub(r"<table>", '<div class="table-wrap"><table>', out)
    out = re.sub(r"</table>", "</table></div>", out)
    out = re.sub(r"<th>(AWS[^<]*)</th>", r'<th class="aws">\1</th>', out)
    out = re.sub(r"<th>(Azure[^<]*)</th>", r'<th class="azure">\1</th>', out)
    out = re.sub(r"<td><strong>AWS</strong></td>", r'<td class="aws"><strong>AWS</strong></td>', out)
    out = re.sub(r"<td><strong>Azure</strong></td>", r'<td class="azure"><strong>Azure</strong></td>', out)
    out = re.sub(r'<a href="(https?://[^"]+)">', r'<a href="\1" target="_blank" rel="noopener">', out)
    # Task-list checkboxes (projects): "- [ ] text"
    counter = {"n": 0}

    def box(m):
        counter["n"] += 1
        return f'<li class="task"><label><input type="checkbox" data-task="{counter["n"] - 1}"> <span>'
    out = re.sub(r"<li>\[ \] ", box, out)
    out = re.sub(r'(<li class="task"><label>.*?)</li>', lambda m: m.group(1) + "</span></label></li>", out, flags=re.S)
    return out, len(quizzes)


# ---------------------------------------------------------------- data

def load_days() -> list[dict]:
    days = []
    for mod in SITE["modules"]:
        for meta, body in split_front_matter((CONTENT / "days" / mod["file"]).read_text()):
            meta["module"] = mod
            meta["body"] = body
            meta["title"] = meta["title"].replace(" - ", " – ")
            days.append(meta)
    days.sort(key=lambda d: d["day"])
    nums = [d["day"] for d in days]
    if nums != list(range(1, len(days) + 1)):
        raise SystemExit(f"Day numbers must run 1..N without gaps, got {nums}")
    return days


def load_projects() -> list[dict]:
    projects = []
    for meta, body in split_front_matter((CONTENT / "projects" / "projects.md").read_text()):
        meta["body"] = body
        meta["title"] = meta["title"].replace(" - ", " – ")
        projects.append(meta)
    return projects


VIDEO_BY_ID = {v["id"]: v for v in VIDEOS}


def video_files(vid: str) -> tuple[Path, Path]:
    return OUT / "videos" / f"{vid}.mp4", OUT / "videos" / f"{vid}.jpg"


def video_duration(vid: str) -> str:
    meta = OUT / "videos" / f"{vid}.json"
    if meta.exists():
        secs = round(json.loads(meta.read_text()).get("seconds", 0))
        return f"{secs // 60}:{secs % 60:02d}"
    return ""


# ---------------------------------------------------------------- layout

NAV = [("index.html", "Route"), ("projects/index.html", "Projects"), ("videos.html", "Videos"),
       ("practice/index.html", "Practice exams"),
       ("cheatsheet.html", "Service map"), ("exams.html", "Exams")]


def page(title: str, body: str, root: str, active: str, desc: str = "", body_class: str = "", scripts: str = "") -> str:
    nav = "".join(
        f'<a href="{root}{href}"{" aria-current=\"page\"" if href == active else ""}>{label}</a>' for href, label in NAV
    )
    full_title = f"{title} | {SITE['short_title']}" if title != SITE["title"] else title
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc or SITE['tagline'])}">
<meta name="theme-color" content="#17202E">
<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/fira-regular.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="{root}assets/style.css">
<script defer src="{root}assets/app.js"></script>{scripts}
</head>
<body class="{body_class}" data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="top-inner">
    <a class="brand" href="{root}index.html" aria-label="{esc(SITE['title'])}, home">
      <svg class="brand-mark" viewBox="0 0 32 32" aria-hidden="true"><path d="M4 22 H14 a6 6 0 0 0 6 -6 V10 H28" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/><circle cx="4" cy="22" r="3.5" fill="var(--paper)" stroke="currentColor" stroke-width="2.5"/><circle cx="28" cy="10" r="3.5" fill="var(--paper)" stroke="currentColor" stroke-width="2.5"/></svg>
      <span>{esc(SITE['short_title'])}</span>
    </a>
    <nav class="nav" aria-label="Main">{nav}</nav>
    <a class="progress-pill" href="{root}index.html#route" data-progress-pill><span data-done-count>0</span> of 50</a>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="foot">
  <div class="foot-inner">
    <p>Built for one engineer's 50-day plan. Content checked against the AWS and Microsoft exam guides in November 2026; cloud services change often, so follow the official links when in doubt.</p>
    <p class="foot-actions">
      <button type="button" class="linkish" data-export>Back up my progress</button>
      <label class="linkish">Restore progress<input type="file" accept="application/json" data-import hidden></label>
      <a href="{SITE['repo']}" target="_blank" rel="noopener">Source on GitHub</a>
    </p>
  </div>
</footer>
</body>
</html>
"""


def chips(items, kind: str) -> str:
    if not items:
        return ""
    label = "AWS" if kind == "aws" else "Azure"
    lis = "".join(f"<li>{esc(str(i))}</li>" for i in items)
    return f'<div class="chips {kind}"><span class="chips-label">{label}</span><ul>{lis}</ul></div>'


def video_figure(vid: str, root: str, lazy_label: str = "") -> str:
    v = VIDEO_BY_ID.get(vid)
    mp4, jpg = video_files(vid)
    if not v or not mp4.exists():
        return ""
    lines = "".join(f"<p>{esc(t)}</p>" for t in transcript(v))
    dur = video_duration(vid)
    return f"""<figure class="video" id="video">
  <video controls preload="none" playsinline poster="{root}videos/{vid}.jpg" src="{root}videos/{vid}.mp4"></video>
  <figcaption><strong>{esc(v['title'])}</strong>{f' <span class="dur">{dur}</span>' if dur else ''}{lazy_label}</figcaption>
  <details class="transcript"><summary>Read the transcript</summary>{lines}</details>
</figure>"""


# ---------------------------------------------------------------- pages

def route_svg(days: list[dict]) -> str:
    """The 50 stops as a snaking transit line: 5 rows of 10 stops, two modules per row."""
    W, left, right, top, gap = 1200, 70, 1130, 74, 100
    step = (right - left) / 9
    pts = []
    for i, d in enumerate(days):
        row, col = divmod(i, 10)
        x = left + (col if row % 2 == 0 else 9 - col) * step
        pts.append((x, top + row * gap, d))
    segs, labels, stops = [], [], []
    for i in range(1, len(pts)):
        (x0, y0, _), (x1, y1, d) = pts[i - 1], pts[i]
        color = d["module"]["color"]
        if y0 == y1:
            segs.append(f'<path d="M{x0:.1f} {y0} H{x1:.1f}" stroke="{color}"/>')
        else:  # row change: half circle at the end of the row
            r = gap / 2
            sweep = 1 if x0 > W / 2 else 0
            segs.append(f'<path d="M{x0:.1f} {y0} a{r} {r} 0 0 {sweep} 0 {gap}" stroke="{color}"/>')
    for mod in SITE["modules"]:
        mdays = [p for p in pts if p[2]["module"]["id"] == mod["id"]]
        xs = [p[0] for p in mdays]
        y = mdays[0][1]
        labels.append(
            f'<text class="mlabel" x="{(min(xs) + max(xs)) / 2:.1f}" y="{y - 26}" text-anchor="middle">'
            f'<tspan class="mnum" fill="{mod["color"]}">{mod["id"]}</tspan> {esc(mod["name"])}</text>'
        )
    for x, y, d in pts:
        c = d["module"]["color"]
        stops.append(
            f'<a href="days/day-{d["day"]:02d}.html" class="stop" data-day="{d["day"]}" style="--c:{c}">'
            f'<title>Day {d["day"]}: {esc(d["title"])}</title>'
            f'<circle cx="{x:.1f}" cy="{y}" r="15"/>'
            f'<text x="{x:.1f}" y="{y + 4.5}" text-anchor="middle">{d["day"]}</text></a>'
        )
    h = top + 4 * gap + 40
    return (f'<svg class="route-map" viewBox="0 0 {W} {h}" role="img" aria-labelledby="route-title">'
            f'<title id="route-title">Route map of the 50 days in 10 modules</title>'
            f'<g class="lines" fill="none" stroke-width="9" stroke-linecap="round">{"".join(segs)}</g>'
            f'{"".join(labels)}<g class="stops">{"".join(stops)}</g></svg>')


def build_index(days, projects):
    by_mod = {}
    for d in days:
        by_mod.setdefault(d["module"]["id"], []).append(d)
    ticks = "".join(
        f'<a href="days/day-{d["day"]:02d}.html" class="tick" data-day="{d["day"]}" style="--c:{d["module"]["color"]}" '
        f'aria-label="Day {d["day"]}"></a>' for d in days
    )
    mods_html = []
    for mod in SITE["modules"]:
        ds = by_mod[mod["id"]]
        rows = "".join(
            f'<li class="station" data-day="{d["day"]}" data-search="{esc((d["title"] + " " + d["summary"] + " " + " ".join(map(str, d.get("aws", []) + d.get("azure", [])))).lower())}">'
            f'<a href="days/day-{d["day"]:02d}.html"><span class="dot" aria-hidden="true"></span>'
            f'<span class="d-num">Day {d["day"]}</span><span class="d-title">{esc(d["title"])}</span>'
            f'<span class="d-time">{esc(str(d.get("time", "")))}</span></a></li>'
            for d in ds
        )
        vid = VIDEO_BY_ID.get(mod.get("video", ""))
        vlink = (f'<a class="mod-video" href="days/day-{ds[0]["day"]:02d}.html#video">Watch: {esc(vid["title"])}</a>'
                 if vid and video_files(vid["id"])[0].exists() else "")
        mods_html.append(f"""<section class="module" style="--c:{mod['color']}" aria-labelledby="m{mod['id']}">
  <header><h3 id="m{mod['id']}"><span class="m-id">{mod['id']}</span> {esc(mod['name'])}</h3>
  <p>{esc(mod['blurb'])}</p>{vlink}</header>
  <ol class="line">{rows}</ol>
</section>""")
    proj_rows = "".join(
        f'<li><a href="projects/{p["id"]}.html"><span class="p-title">{esc(p["title"])}</span>'
        f'<span class="p-meta"><span>{esc(p["level"])}</span><span>after day {p["after_day"]}</span><span>{esc(p["effort"])}</span></span></a></li>'
        for p in projects
    )
    body = f"""
<section class="hero">
  <div class="hero-text">
    <h1>{esc(SITE['title'])}</h1>
    <p class="lede">A daily plan for AWS and Azure side by side: a lesson, a lab you can run and a short quiz each day, with ten explainer videos and eight portfolio projects along the way.</p>
    <div class="hero-actions">
      <a class="btn primary" href="days/day-01.html" data-continue>Start day 1</a>
      <span class="status" data-status></span>
    </div>
  </div>
  <div class="ticks" aria-hidden="true">{ticks}</div>
</section>
<section class="route" id="route" aria-label="Route map">
  {route_svg(days)}
</section>
<section class="plan" aria-labelledby="plan-h">
  <div class="plan-inner">
    <h2 id="plan-h">How each day works</h2>
    <ol class="how">
      <li><strong>Read</strong> the lesson, about 30 minutes. Every topic is shown on AWS and Azure together.</li>
      <li><strong>Build</strong> the lab, 60–90 minutes, in your own study accounts with budgets switched on.</li>
      <li><strong>Check</strong> yourself with the quiz, then mark the day done. Progress stays in this browser; back it up from the footer to move it to another device.</li>
    </ol>
    <form class="start-date" data-start-form>
      <label for="start">My start date</label>
      <input type="date" id="start" name="start">
      <button class="btn quiet" type="submit">Save</button>
      <span class="start-note" data-start-note>Set it to see whether you're on schedule.</span>
    </form>
  </div>
</section>
<section class="syllabus" aria-labelledby="syl-h">
  <div class="syllabus-head">
    <h2 id="syl-h">All 50 days</h2>
    <label class="filter"><span class="sr">Filter days</span><input type="search" placeholder="Filter by topic or service, e.g. DynamoDB" data-filter></label>
  </div>
  <p class="filter-empty" data-filter-empty hidden>No day matches that search. Try a service name such as “Front Door” or a topic such as “DR”.</p>
  <div class="modules">{''.join(mods_html)}</div>
</section>
<section class="projects-teaser" aria-labelledby="px-h">
  <h2 id="px-h">Practice exams</h2>
  <p>Timed mocks for each certification, plus a quick 30-question quiz from the daily lessons.</p>
  <ol class="proj-list px-mini">
    <li><a href="practice/saa-c03.html"><span class="p-title">SAA-C03 full-length mock</span><span class="p-meta"><span>65 questions</span><span>130 minutes</span><span data-best="saa-c03"></span></span></a></li>
    <li><a href="practice/az-104.html"><span class="p-title">AZ-104 practice exam</span><span class="p-meta"><span>40 questions</span><span>100 minutes</span><span data-best="az-104"></span></span></a></li>
    <li><a href="practice/az-305.html"><span class="p-title">AZ-305 practice exam with a case study</span><span class="p-meta"><span>40 questions</span><span>100 minutes</span><span data-best="az-305"></span></span></a></li>
    <li><a href="practice/mixed.html"><span class="p-title">Quick quiz from the daily lessons</span><span class="p-meta"><span>30 questions</span><span>45 minutes</span><span data-best="mixed"></span></span></a></li>
  </ol>
</section>
<section class="projects-teaser" aria-labelledby="proj-h">
  <h2 id="proj-h">Practice projects</h2>
  <p>Each project is a portfolio piece you can show in interviews. Start them after the day listed.</p>
  <ol class="proj-list">{proj_rows}</ol>
</section>
"""
    return page(SITE["title"], body, "", "index.html", body_class="home")


def build_day(d, days):
    n, mod = d["day"], d["module"]
    root = "../"
    content, nquiz = render_md(d["body"], f"d{n}")
    prev_d = days[n - 2] if n > 1 else None
    next_d = days[n] if n < len(days) else None
    first_of_module = next(x for x in days if x["module"]["id"] == mod["id"])["day"] == n
    vid = video_figure(mod.get("video", ""), root) if first_of_module else ""
    if not first_of_module and mod.get("video") in VIDEO_BY_ID and video_files(mod["video"])[0].exists():
        first = next(x for x in days if x["module"]["id"] == mod["id"])["day"]
        vid_link = f'<p class="video-link">This module’s video is on <a href="day-{first:02d}.html#video">day {first}</a>.</p>'
    else:
        vid_link = ""
    project = ""
    if d.get("project"):
        project = f'<a class="fact proj" href="../projects/{d["project"]}.html">Project {d["project"][1:]}</a>'
    exams = "".join(f"<li>{esc(e)}</li>" for e in d.get("exams", []))
    pos_in_mod = n - next(x for x in days if x["module"]["id"] == mod["id"])["day"] + 1
    pager = '<nav class="pager" aria-label="Previous and next day">'
    pager += (f'<a class="prev" href="day-{prev_d["day"]:02d}.html"><span>Previous: day {prev_d["day"]}</span>{esc(prev_d["title"])}</a>'
              if prev_d else '<span></span>')
    pager += (f'<a class="next" href="day-{next_d["day"]:02d}.html"><span>Next: day {next_d["day"]}</span>{esc(next_d["title"])}</a>'
              if next_d else '<a class="next" href="../projects/p8.html"><span>Next</span>Capstone project</a>')
    pager += "</nav>"
    edit = f'{SITE["repo"]}/blob/main/content/days/{mod["file"]}'
    body = f"""
<article class="day" style="--c:{mod['color']}" data-day-page="{n}">
  <header class="day-head">
    <div class="day-line" aria-hidden="true">{''.join(f'<span class="{"on" if i + 1 == pos_in_mod else ""}"></span>' for i in range(5))}</div>
    <p class="day-where"><a href="../index.html#m{mod['id']}">Module {mod['id']}: {esc(mod['name'])}</a></p>
    <h1><span class="day-n">Day {n}</span> {esc(d['title'])}</h1>
    <p class="lede">{esc(d['summary'])}</p>
    <div class="facts">
      <span class="fact">About {esc(str(d.get('time', '2 h')))}</span>
      {f'<ul class="fact exams" aria-label="Exams">{exams}</ul>' if exams else ''}
      {project}
    </div>
    {chips(d.get('aws'), 'aws')}{chips(d.get('azure'), 'azure')}
  </header>
  {vid}{vid_link}
  <div class="prose">
{content}
  </div>
  <div class="done-bar">
    <button type="button" class="btn primary" data-toggle-done>Mark day {n} as done</button>
    <a class="linkish" href="{edit}" target="_blank" rel="noopener">Suggest a fix on GitHub</a>
  </div>
  {pager}
</article>"""
    return page(f"Day {n}: {d['title']}", body, root, "", desc=d["summary"], body_class="day-page")


def build_projects(projects):
    rows = []
    for p in projects:
        rows.append(f"""<li><a href="{p['id']}.html">
  <span class="p-title">{esc(p['title'])}</span>
  <span class="p-sum">{esc(p['summary'])}</span>
  <span class="p-meta"><span>{esc(p['level'])}</span><span>after day {p['after_day']}</span><span>{esc(p['effort'])}</span></span>
  <span class="p-progress" data-proj-progress="{p['id']}"></span></a></li>""")
    body = f"""<div class="page-head"><h1>Practice projects</h1>
<p class="lede">Eight hands-on builds that turn the daily lessons into portfolio evidence. Tick off acceptance criteria as you go; the list remembers your progress.</p></div>
<ol class="proj-list big">{''.join(rows)}</ol>"""
    yield "projects/index.html", page("Practice projects", body, "../", "projects/index.html")
    for i, p in enumerate(projects):
        content, _ = render_md(p["body"], p["id"])
        nxt = projects[i + 1] if i + 1 < len(projects) else None
        prv = projects[i - 1] if i > 0 else None
        pager = '<nav class="pager" aria-label="Previous and next project">'
        pager += (f'<a class="prev" href="{prv["id"]}.html"><span>Previous project</span>{esc(prv["title"])}</a>' if prv else "<span></span>")
        pager += (f'<a class="next" href="{nxt["id"]}.html"><span>Next project</span>{esc(nxt["title"])}</a>' if nxt else "<span></span>")
        pager += "</nav>"
        body = f"""<article class="project" data-project="{p['id']}">
  <header class="day-head">
    <p class="day-where"><a href="index.html">Practice projects</a></p>
    <h1><span class="day-n">Project {p['id'][1:]}</span> {esc(p['title'])}</h1>
    <p class="lede">{esc(p['summary'])}</p>
    <div class="facts"><span class="fact">{esc(p['level'])}</span><a class="fact" href="../days/day-{p['after_day']:02d}.html">Start after day {p['after_day']}</a><span class="fact">{esc(p['effort'])}</span></div>
    {chips([x for x in p.get('aws', []) if x != 'Your choice'], 'aws')}{chips([x for x in p.get('azure', []) if x != 'Your choice'], 'azure')}
  </header>
  <div class="prose">{content}</div>
  {pager}
</article>"""
        yield f"projects/{p['id']}.html", page(f"Project {p['id'][1:]}: {p['title']}", body, "../", "projects/index.html", desc=p["summary"])


def build_videos(days):
    items = []
    for mod in SITE["modules"]:
        vid = mod.get("video")
        v = VIDEO_BY_ID.get(vid)
        if not v or not video_files(vid)[0].exists():
            continue
        first = next(x for x in days if x["module"]["id"] == mod["id"])["day"]
        dur = video_duration(vid)
        lines = "".join(f"<p>{esc(t)}</p>" for t in transcript(v))
        items.append(f"""<li style="--c:{mod['color']}">
  <video controls preload="none" playsinline poster="videos/{vid}.jpg" src="videos/{vid}.mp4"></video>
  <div class="v-text"><h2>{esc(v['title'])}</h2>
  <p class="v-meta"><a href="days/day-{first:02d}.html">Module {mod['id']}: {esc(mod['name'])}</a>{f' <span class="dur">{dur}</span>' if dur else ''}</p>
  <p>{esc(v['summary'])}</p>
  <details class="transcript"><summary>Read the transcript</summary>{lines}</details></div>
</li>""")
    if not items:
        items.append("<li><p>Videos haven't been rendered yet. Run <code>python3 tools/render_videos.py</code>.</p></li>")
    body = f"""<div class="page-head"><h1>Video tutorials</h1>
<p class="lede">Ten short explainers, one per module, each about a minute and a half. They have captions on screen and no voice-over, so they work on a train or in a library.</p></div>
<ol class="video-list">{''.join(items)}</ol>"""
    return page("Video tutorials", body, "", "videos.html")


def build_cheatsheet():
    groups = []
    for cat, rows in CHEATSHEET.items():
        trs = "".join(
            f'<tr data-search="{esc((need + " " + a + " " + z + " " + note).lower())}"><th scope="row">{esc(need)}</th>'
            f'<td>{esc(a)}</td><td>{esc(z)}</td><td class="note">{esc(note)}</td></tr>'
            for need, a, z, note in rows
        )
        slug = re.sub(r"[^a-z]+", "-", cat.lower()).strip("-")
        groups.append(f"""<section class="map-group" id="{slug}"><h2>{esc(cat)}</h2>
<div class="table-wrap"><table class="map"><thead><tr><th scope="col">Need</th><th scope="col" class="aws">AWS</th><th scope="col" class="azure">Azure</th><th scope="col">Note</th></tr></thead>
<tbody>{trs}</tbody></table></div></section>""")
    toc = "".join(f'<a href="#{re.sub(r"[^a-z]+", "-", c.lower()).strip("-")}">{esc(c)}</a>' for c in CHEATSHEET)
    body = f"""<div class="page-head"><h1>AWS and Azure service map</h1>
<p class="lede">The building block you need, and what each cloud calls it. The match is rarely exact, so the notes flag the differences that come up in exams and design reviews.</p>
<label class="filter wide"><span class="sr">Filter services</span><input type="search" placeholder="Search, e.g. queue, Key Vault, CDN" data-map-filter></label>
<nav class="map-toc" aria-label="Categories">{toc}</nav></div>
<p class="filter-empty" data-map-empty hidden>Nothing matches. Try a broader word such as “database” or “firewall”.</p>
{''.join(groups)}"""
    return page("AWS and Azure service map", body, "", "cheatsheet.html")


def practice_link(code: str) -> str:
    if (CONTENT / "exams" / f"{code.lower()}.md").exists():
        return f'<a class="btn quiet" href="practice/{code.lower()}.html">Take the {esc(code)} practice exam</a> '
    return ""


def build_exams():
    cards = []
    for e in SITE["exams"]:
        doms = "".join(
            f'<li><span class="dom">{esc(name)}</span><span class="w">{esc(w)}</span>'
            f'<span class="bar" style="--w:{re.findall(r"[0-9]+", w)[-1]}%"></span></li>' for name, w in e["domains"]
        )
        cards.append(f"""<section class="exam {'aws' if e['code'].startswith(('SA', 'SAP')) else 'azure'}">
<h2><span class="code">{esc(e['code'])}</span> {esc(e['name'])}</h2>
<p class="exam-facts"><span>{esc(e['format'])}</span><span>Suggested timing: {esc(e['when'])}</span></p>
<ul class="domains">{doms}</ul>
<p class="exam-links">{practice_link(e['code'])}<a href="{e['url']}" target="_blank" rel="noopener">Official exam guide for {esc(e['code'])}</a></p>
</section>""")
    body = f"""<div class="page-head"><h1>Exams and timing</h1>
<p class="lede">The 50 days cover the content of all three core exams. Book them as checkpoints: AWS first, then the two Azure exams. The Azure Solutions Architect Expert badge needs both AZ-104 and AZ-305, in either order.</p></div>
<div class="exams">{''.join(cards)}</div>
<section class="prose exam-tips">
<h2>Before you book</h2>
<ul>
<li>Score at least 75–80% on the official practice questions (AWS Skill Builder, Microsoft Learn practice assessments) two days in a row.</li>
<li>Re-take the quizzes on this site for every module without notes. Anything below 2 of 3 is a day to revisit.</li>
<li>Online proctored exams need a quiet room, a clean desk and a webcam check; test centres in Sydney and Manila avoid home-setup surprises.</li>
<li>Exam guides change. Check the official guide in the week you book.</li>
</ul>
</section>"""
    return page("Exams and timing", body, "", "exams.html")


def build_404():
    body = """<div class="page-head"><h1>That page isn't on the route</h1>
<p class="lede">The address may have a typo, or the page moved. Go back to the <a href="/index.html">route map</a> to find the day you want.</p></div>"""
    return page("Page not found", body, "/", "")


# ---------------------------------------------------------------- practice exams

EXAM_LINE = re.compile(r"^(@|\? |- |\* |> |:: )")


def parse_exam(path: Path) -> dict:
    """content/exams/*.md: front matter, then @domain lines, '? ' stems, '- '/'* ' options (* = correct),
    '> ' explanations, and ':: case Title' ... '::' ... ':: endcase' case-study blocks."""
    (meta, body), = split_front_matter(path.read_text())
    questions, cases = [], []
    domain, q, case_idx, case_lines, in_case_text = None, None, None, [], False
    for n, raw in enumerate(body.splitlines(), 1):
        line = raw.rstrip()
        where = f"{path.name}:{n}"
        if in_case_text:
            if line.strip() == "::":
                cases[-1]["html"] = MD.render("\n".join(case_lines))
                in_case_text, case_lines = False, []
            else:
                case_lines.append(line)
            continue
        if not line.strip():
            continue
        if line.startswith(":: case "):
            cases.append({"title": line[8:].strip(), "html": ""})
            case_idx, in_case_text = len(cases) - 1, True
        elif line.strip() == ":: endcase":
            case_idx = None
        elif line.startswith("@"):
            domain = line[1:].strip()
            if domain not in meta["domains"]:
                raise SystemExit(f"{where}: unknown domain {domain!r}")
        elif line.startswith("? "):
            if domain is None:
                raise SystemExit(f"{where}: question before any @domain line")
            q = {"d": domain, "q": line[2:].strip(), "o": [], "a": [], "w": "", "c": case_idx}
            questions.append(q)
        elif line[:2] in ("- ", "* ") and q is not None:
            if line[:2] == "* ":
                q["a"].append(len(q["o"]))
            q["o"].append(line[2:].strip())
        elif line.startswith("> ") and q is not None:
            q["w"] = (q["w"] + " " + line[2:].strip()).strip()
        else:
            raise SystemExit(f"{where}: can't read this line: {line!r}")
    for i, q in enumerate(questions, 1):
        label = f"{path.name} question {i} ({q['q'][:50]}...)"
        if len(q["o"]) < 3 or not q["a"] or not q["w"]:
            raise SystemExit(f"{label}: needs 3+ options, a * answer and a > explanation")
        if len(set(q["o"])) != len(q["o"]):
            raise SystemExit(f"{label}: duplicate options")
        m = re.search(r"\(Choose (two|three)\.\)", q["q"])
        expected = {"two": 2, "three": 3}[m.group(1)] if m else 1
        if len(q["a"]) != expected:
            raise SystemExit(f"{label}: has {len(q['a'])} answers but the stem asks for {expected}")
    meta["questions"], meta["cases"] = questions, cases
    return meta


def load_exams() -> list[dict]:
    exams = [parse_exam(p) for p in sorted((CONTENT / "exams").glob("*.md"))]
    return sorted(exams, key=lambda e: e["after_day"])


def mixed_quiz(days) -> dict:
    questions = []
    for d in days:
        for block in QUIZ_RE.findall(d["body"]):
            for q in parse_quiz(block):
                questions.append({"d": f"m{d['module']['id']}", "q": q["q"], "o": q["options"], "a": [q["answer"]],
                                  "w": q["why"] + f" (Day {d['day']})", "c": None, "t": d.get("exams", [])})
    return {"id": "mixed", "code": "Mixed", "title": "Quick quiz from the daily lessons",
            "summary": "30 random questions from the 150 daily quizzes, with results by module. About 45 minutes.",
            "minutes": 45, "pass": 70, "after_day": 1, "vendor": "both", "sample": 30,
            "domains": {f"m{m['id']}": m["name"] for m in SITE["modules"]}, "questions": questions, "cases": []}


def exam_json(e: dict) -> str:
    data = {
        "id": e["id"], "code": e["code"], "minutes": e["minutes"], "pass": e["pass"], "sample": e.get("sample"),
        "domains": e["domains"], "cases": e["cases"],
        "questions": [{"d": q["d"], "q": inline_md(q["q"]), "o": [inline_md(o) for o in q["o"]], "a": q["a"],
                       "w": inline_md(q["w"]), "c": q["c"], **({"t": q["t"]} if "t" in q else {})} for q in e["questions"]],
    }
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def exam_facts(e: dict) -> str:
    n = e.get("sample") or len(e["questions"])
    multi = sum(1 for q in e["questions"] if len(q["a"]) > 1)
    facts = [f"{n} questions", f"{e['minutes']} minutes", f"{e['pass']}% to pass"]
    if multi and not e.get("sample"):
        facts.append(f"{multi} choose-two questions")
    if e["cases"]:
        facts.append(f"{len(e['cases'])} case study")
    return "".join(f"<li>{esc(f)}</li>" for f in facts)


def build_practice(exams: list[dict], mixed: dict):
    rows = []
    for e in exams + [mixed]:
        tag = {"aws": "aws", "azure": "azure"}.get(e["vendor"], "")
        rows.append(f"""<li class="px {tag}"><a href="{e['id']}.html">
  <span class="px-code">{esc(e['code'])}</span>
  <span class="px-title">{esc(e['title'])}</span>
  <span class="px-sum">{esc(e['summary'])}</span>
  <span class="px-when">{'Any time' if e['id'] == 'mixed' else f"Best after day {e['after_day']}"}</span>
  <span class="px-best" data-best="{e['id']}"></span></a></li>""")
    body = f"""<div class="page-head"><h1>Practice exams</h1>
<p class="lede">Timed mock exams written in the style of the real ones: scenario questions, choose-two questions and an AZ-305 case study. Every answer comes with an explanation. Take each one in exam mode for a realistic score, or in practice mode to learn as you go.</p></div>
<ol class="px-list">{''.join(rows)}</ol>
<section class="px-history" aria-labelledby="hist-h"><h2 id="hist-h">Your attempts</h2>
<p class="px-empty" data-hist-empty>No attempts yet. Your scores will appear here, saved in this browser.</p>
<div class="table-wrap" data-hist-wrap hidden><table><thead><tr><th scope="col">Date</th><th scope="col">Exam</th><th scope="col">Mode</th><th scope="col">Score</th></tr></thead><tbody data-hist></tbody></table></div></section>
<section class="prose px-tips"><h2>How to use them</h2>
<ul>
<li>These are original questions, not copies of real exam items. They cover the same domains in the same proportions.</li>
<li>Scores here are a straight percentage. AWS and Microsoft use scaled scores (720 and 700 out of 1000), so aim for 80% or more before you book.</li>
<li>Questions and answer options are shuffled on every attempt. If you leave the page, the attempt and its timer pause until you come back.</li>
</ul></section>"""
    yield "practice/index.html", page("Practice exams", body, "../", "practice/index.html",
                                       desc="Timed practice exams for SAA-C03, AZ-104 and AZ-305.")
    for e in exams + [mixed]:
        domains = "".join(
            f"<li><span class=\"dom\">{esc(name)}</span><span class=\"w\">{sum(1 for q in e['questions'] if q['d'] == k)} questions</span></li>"
            for k, name in e["domains"].items()
        ) if not e.get("sample") else ""
        source = ""
        if e.get("sample"):
            source = """<label class="source"><span>Draw questions from</span><select data-source>
<option value="all">All 50 days</option><option value="SAA-C03">Days that cover SAA-C03</option>
<option value="AZ-104">Days that cover AZ-104</option><option value="AZ-305">Days that cover AZ-305</option></select></label>"""
        body = f"""<article class="exam-page" data-exam="{e['id']}">
<header class="page-head"><p class="day-where"><a href="index.html">Practice exams</a></p>
<h1><span class="day-n">{esc(e['code'])}</span> {esc(e['title'])}</h1>
<p class="lede">{esc(e['summary'])}</p></header>
<section data-view="intro" class="exam-intro">
  <ul class="exam-facts-list">{exam_facts(e)}</ul>
  <fieldset class="mode"><legend>Choose a mode</legend>
    <label><input type="radio" name="mode" value="exam" checked><span><strong>Exam mode</strong>Timed, with your score and every explanation at the end.</span></label>
    <label><input type="radio" name="mode" value="practice"><span><strong>Practice mode</strong>No timer. Check each answer and read why as you go.</span></label>
  </fieldset>
  {source}
  <div class="intro-actions"><button type="button" class="btn primary" data-start>Start {'the quiz' if e.get('sample') else 'the exam'}</button>
  <button type="button" class="btn quiet" data-resume hidden></button></div>
  <div data-history class="exam-history"></div>
  {f'<details class="dom-mix"><summary>Questions per domain</summary><ul class="dom-list">{domains}</ul></details>' if domains else ''}
</section>
<section data-view="run" class="exam-run" hidden>
  <div class="run-bar">
    <span class="pos" data-pos></span>
    <span class="timer" data-timer role="timer" aria-live="off"></span>
    <button type="button" class="chip-btn" data-flag aria-pressed="false">Flag for review</button>
    <button type="button" class="chip-btn" data-map-toggle aria-expanded="false" aria-controls="qmap">Question map</button>
  </div>
  <div class="qmap-wrap" id="qmap" data-map-wrap><div class="qmap" data-map hidden></div></div>
  <p class="map-summary" data-map-summary></p>
  <details class="case" data-case hidden><summary></summary><div class="case-body prose"></div></details>
  <div class="exam-q" data-q></div>
  <p class="feedback" data-feedback tabindex="-1" hidden></p>
  <div class="run-nav">
    <button type="button" class="btn quiet" data-prev>Previous</button>
    <button type="button" class="btn quiet" data-check hidden>Check answer</button>
    <button type="button" class="btn primary" data-next>Next question</button>
  </div>
  <div class="confirm" data-confirm role="alertdialog" aria-labelledby="confirm-h" hidden>
    <h2 id="confirm-h">Submit your answers?</h2><p data-confirm-text></p>
    <div class="intro-actions"><button type="button" class="btn primary" data-submit-now>Submit answers</button>
    <button type="button" class="btn quiet" data-keep-going>Keep going</button></div>
  </div>
  <p class="finish-early"><button type="button" class="linkish" data-finish>Finish and see my score</button></p>
</section>
<section data-view="results" class="exam-results" hidden></section>
</article>
<script type="application/json" id="exam-data">{exam_json(e)}</script>"""
        yield f"practice/{e['id']}.html", page(f"{e['code']} practice exam" if e["id"] != "mixed" else e["title"], body, "../",
                                               "practice/index.html", desc=e["summary"],
                                               scripts='\n<script defer src="../assets/exam.js"></script>')


# ---------------------------------------------------------------- main

def write(rel: str, text: str):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def main():
    days, projects = load_days(), load_projects()
    # Clean generated HTML but keep rendered videos and fonts.
    for p in (list(OUT.glob("*.html")) + list((OUT / "days").glob("*.html")) + list((OUT / "projects").glob("*.html"))
              + list((OUT / "practice").glob("*.html"))):
        p.unlink()
    for f in ASSETS_SRC.iterdir():
        if f.is_file():
            shutil.copy2(f, OUT / "assets" / f.name)
    write("index.html", build_index(days, projects))
    for d in days:
        write(f"days/day-{d['day']:02d}.html", build_day(d, days))
    for rel, text in build_projects(projects):
        write(rel, text)
    exams = load_exams()
    for rel, text in build_practice(exams, mixed_quiz(days)):
        write(rel, text)
    write("videos.html", build_videos(days))
    write("cheatsheet.html", build_cheatsheet())
    write("exams.html", build_exams())
    write("404.html", build_404())
    write("robots.txt", "User-agent: *\nAllow: /\n")
    nq = sum(len(QUIZ_RE.findall(d["body"])) for d in days)
    nx = ", ".join(f"{e['code']} ({len(e['questions'])} questions)" for e in exams)
    print(f"Built {len(days)} days, {len(projects)} projects, {len(VIDEOS)} video definitions, {nq} quizzes, practice exams: {nx}, into {OUT}")


if __name__ == "__main__":
    main()
