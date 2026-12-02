"""Xuất tài liệu học (notes/*.md, flashcards) của từng khóa ra HTML, nhóm theo ngày học, kèm trang mục lục tổng hợp.

    python scripts/export_notes_html.py                 # mọi khóa đang active (courses.json)
    python scripts/export_notes_html.py --course ccdv-p # một khóa (id hoặc alias)

Cổng tổng hợp mọi khóa: courses/index.html (danh sách khóa → khóa → chủ đề, đề thi, flashcards).
Kết quả của từng khóa trong courses/<id>/notes/html/ (tạo lại toàn bộ mỗi lần chạy):
    index.html              mục lục: lịch theo tuần (trạng thái, điểm, tài liệu) + danh sách theo chủ đề
    flashcards.html         ôn flashcard tương tác (lật thẻ, tự chấm, lưu tiến độ trong trình duyệt);
                            mở sẵn một nhóm: flashcards.html#g=Reliability%20%26%20Fallback
    self-assessment.html    chấm 1–5 từng skill của Exam Guide mục 5, tự lưu vào notes/self-assessment.md
    samples.html            làm câu mẫu Exam Guide mục 7: chấm, giải thích, lưu kết quả vào self-assessment.md, câu sai vào traps.md
                            (hai trang trên lưu file qua scripts/notes_server.py — hook SessionStart tự bật; mở từ file://
                            thì trang tự chuyển sang http://127.0.0.1:8765/…)
    <yyyymmdd>/<slug>.html  bài của ngày học đó: nhiệm vụ trong ngày + phần note tương ứng
                            ("phần N" trong lịch → chỉ phần N nếu note chia phần; không thì cả note)
    topics/<slug>.html      bản đầy đủ của từng note, flashcards
    exams.html              danh sách đề quiz/mock của khóa, điểm, link đề và kết quả
    results.html            📊 kết quả & trạng thái: tiến độ, tỉ lệ đúng từng bài, xu hướng qua các lần làm,
                            tiến bộ theo chủ đề, % đúng theo domain, mức sẵn sàng
    exams/<id>.html         trang làm bài (chỉ dựng từ <id>.md, không có đáp án): chọn đáp án, đánh dấu đoán, đồng hồ;
                            Nộp bài → notes_server.py chấm (exam_web.grade) và lưu kết quả ngay
                            exams/<id>.result*.html kết quả đã chấm
                            (không bao giờ đọc hay xuất *.key.md)
Ngày gốc đã có buổi "Bù MM-dd" thay thế không có thư mục riêng; mục lục ghi "dời sang …".
"""
import csv
import hashlib
import html
import json
import os
import re
from urllib.parse import quote
import shutil
import sys
from datetime import date
from pathlib import Path

import argparse

import markdown

from export_exam_docx import APEX_TYPES, KEYWORDS_BY_KIND, LANGS, TOKEN

from courselib import (PROFILE_MD, ROOT, add_course_arg, agenda_items, agenda_status, exam_day, exam_done_days,
                       load_agenda, load_exam_days, selected_courses, source_lang, translation_file, ui_lang, UI_LANGS,
                       load_schedule_tr, schedule_strings)
from selfcheck import parse_samples
from exam_web import exam_meta, parse_exam
from skilljar_index import load as skilljar_load, skilljar_body

# Các biến dưới đây trỏ tới khóa đang xuất; use_course() gán lại cho từng khóa.
COURSE = COURSE_ID = COURSE_DIR = NOTES = OUT = CONFIG = SHORT = FLASH_SRC = None
TOPICS, EXTRA_PAGES = [], []


def use_course(course):
    global COURSE, COURSE_ID, COURSE_DIR, NOTES, OUT, CONFIG, SHORT, FLASH_SRC, TOPICS, EXTRA_PAGES
    COURSE, COURSE_ID, COURSE_DIR, CONFIG = course, course.id, course.dir, course.cfg
    SHORT = course.short
    NOTES = COURSE_DIR / 'notes'
    OUT = NOTES / 'html'
    FLASH_SRC = COURSE_DIR / 'flashcards' / 'flashcards.md'
    TOPICS = [tuple(t) for t in CONFIG['topics']]  # chủ đề chuẩn (courses/<id>/course.json)
    EXTRA_PAGES = [  # (file nguồn, slug, tiêu đề)
        (NOTES / 'traps.md', 'traps', 'Sổ bẫy'),
        (FLASH_SRC, 'flashcards', 'Flashcards'),
        (NOTES / 'release-updates.md', 'release-updates', 'Tính năng beta / mới hơn Exam Guide'),
        (NOTES / 'self-assessment.md', 'self-assessment', 'Tự đánh giá theo Exam Guide'),
        (COURSE_DIR / 'exam-guide.md', 'exam-guide', 'Exam Guide (bản chép)'),
    ]
    global SCHED
    SCHED = load_schedule_tr(COURSE_DIR, course.languages)
TYPE_LABEL = {'setup': 'Khởi động', 'study': 'Học', 'practice': 'Luyện', 'quiz': 'Quiz',
              'mock': 'Mock', 'review': 'Ôn', 'final': 'Nước rút', 'exam': 'Thi', 'rest': 'Nghỉ'}

CSS = """
[hidden]{display:none!important}
button#refresh{font:inherit;font-size:12px;padding:1px 8px;margin-left:6px;border-radius:6px;border:1px solid var(--accent);background:var(--soft);color:var(--fg);cursor:pointer}button#refresh:disabled{opacity:.6;cursor:default}
ul.agenda{list-style:none;padding-left:4px}ul.agenda input{margin:0 6px 0 0;vertical-align:-1px}ul.agenda input:disabled{opacity:.8}details.ag summary{cursor:pointer;color:var(--muted);font-size:13px}
a.ckbtn{display:inline-block;font-size:13px;padding:1px 10px;border-radius:6px;border:1px solid var(--accent);background:var(--soft);color:var(--fg);text-decoration:none}a.ckbtn:hover{background:var(--line)}
:root{--fg:#1f2328;--muted:#59636e;--bg:#fff;--soft:#f6f8fa;--line:#d1d9e0;--accent:#0969da;
--ok:#1a7f37;--warn:#9a6700;--bad:#cf222e;--k:#0000ff;--t:#267f99;--s:#a31515;--c:#008000;--n:#098658;--a:#795e26}
@media (prefers-color-scheme:dark){:root{--fg:#e6edf3;--muted:#9198a1;--bg:#0d1117;--soft:#151b23;
--line:#3d444d;--accent:#4493f8;--ok:#3fb950;--warn:#d29922;--bad:#f85149;--k:#569cd6;--t:#4ec9b0;
--s:#ce9178;--c:#6a9955;--n:#b5cea8;--a:#dcdcaa}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);line-height:1.65;
font-family:"Segoe UI",system-ui,"Yu Gothic UI","Meiryo",sans-serif;font-size:16px}
main{max-width:960px;margin:0 auto;padding:16px 20px 64px}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.top{position:sticky;top:0;z-index:5;background:var(--soft);border-bottom:1px solid var(--line);
padding:8px 20px;font-size:14px;display:flex;gap:16px;flex-wrap:wrap}
h1{font-size:1.9em;border-bottom:1px solid var(--line);padding-bottom:.3em}
h2{font-size:1.5em;border-bottom:1px solid var(--line);padding-bottom:.3em;margin-top:2em}
h3{font-size:1.25em;margin-top:1.8em}h4{font-size:1.08em;margin-top:1.5em}
code{font-family:Consolas,"MS Gothic",monospace;font-size:.9em;background:var(--soft);
padding:.1em .35em;border-radius:4px}
pre{background:var(--soft);border:1px solid var(--line);border-radius:6px;padding:12px 14px;
overflow-x:auto;line-height:1.45}
pre code{background:none;padding:0;font-size:.88em}
table{border-collapse:collapse;display:block;overflow-x:auto;margin:1em 0}
th,td{border:1px solid var(--line);padding:6px 10px;vertical-align:top}
th{background:var(--soft);text-align:left}
blockquote{margin:1em 0;padding:.4em 1em;border-left:4px solid var(--line);color:var(--muted)}
li+li{margin-top:.2em}
.k{color:var(--k)}.t{color:var(--t)}.s{color:var(--s)}.c{color:var(--c);font-style:italic}
.n{color:var(--n)}.a{color:var(--a)}
.task{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:6px;
background:var(--soft);padding:10px 16px;margin:16px 0}
.task h2{border:0;margin:0 0 6px;font-size:1.15em}
.task ul{margin:6px 0;padding-left:20px}.task .meta{color:var(--muted);font-size:14px}
details.toc{border:1px solid var(--line);border-radius:6px;padding:6px 14px;margin:16px 0}
details.toc summary{cursor:pointer;font-weight:600}details.toc ul{padding-left:18px}
.badge{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;
border:1px solid var(--line);white-space:nowrap}
.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}.muted{color:var(--muted)}
tr.today td{background:color-mix(in srgb,var(--accent) 12%,transparent)}
tr.moved td{color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px}
.card{border:1px solid var(--line);border-radius:6px;padding:10px 14px}
"""


def slug(topic):
    return re.sub(r'[^a-z0-9]+', '-', topic.lower().replace('&', ' ')).strip('-')


def gh_slug(value, separator='-'):
    """Anchor kiểu GitHub: giữ chữ có dấu và chữ Nhật, bỏ dấu câu, khoảng trắng → '-'."""
    value = re.sub(r'[^\w\- ]', '', value.strip().lower())
    return value.replace(' ', separator)


def read_csv(rel):
    path = COURSE_DIR / rel
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


# ---------- markdown → HTML ----------

def highlight(code, lang):
    kind, case_sensitive = LANGS.get(lang, (None, False))
    if kind is None:
        return html.escape(code)
    keywords = KEYWORDS_BY_KIND[kind]
    types = APEX_TYPES if kind == 'apex' else set()
    out = []
    for line in code.split('\n'):
        pos, parts = 0, []
        for m in TOKEN.finditer(line):
            if m.lastgroup == 'comment' and ((m.group().startswith('--') and kind != 'sql') or
                                                (m.group().startswith('#') and kind not in ('py', 'sh'))):
                continue
            parts.append(html.escape(line[pos:m.start()]))
            tok, group = m.group(), m.lastgroup
            cls = None
            if group == 'word':
                key = tok if case_sensitive else tok.lower()
                cls = 'k' if key in keywords else 't' if key in types else None
            else:
                cls = {'comment': 'c', 'string': 's', 'annot': 'a', 'number': 'n'}[group]
            parts.append(f'<span class="{cls}">{html.escape(tok)}</span>' if cls else html.escape(tok))
            pos = m.end()
        parts.append(html.escape(line[pos:]))
        out.append(''.join(parts))
    return '\n'.join(out)


def stash_code(text):
    """Thay mọi khối ``` (kể cả nằm trong list) bằng placeholder; markdown gốc không hỗ trợ code lồng."""
    lines, out, blocks, i = text.split('\n'), [], [], 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith('```'):
            indent = line[:len(line) - len(line.lstrip(' '))]
            lang = line.strip()[3:].strip().lower()
            body, i = [], i + 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                raw = lines[i]
                body.append(raw[len(indent):] if raw.startswith(indent) else raw.lstrip(' '))
                i += 1
            i += 1
            label = f' data-lang="{html.escape(lang)}"' if lang else ''
            blocks.append(f'<pre{label}><code>{highlight(chr(10).join(body), lang)}</code></pre>')
            out += ['', f'{indent}@@CODE{len(blocks) - 1}@@', '']
            continue
        out.append(line)
        i += 1
    return '\n'.join(out), blocks


LIST_ITEM = re.compile(r'^\s*(?:[-*+]|\d+\.)\s')


def fix_lists(text):
    """Python-Markdown không mở list khi dòng trước là đoạn văn (CommonMark/GitHub thì có): chèn dòng trống."""
    out = []
    for line in text.split('\n'):
        prev = out[-1] if out else ''
        if LIST_ITEM.match(line) and prev.strip() and not LIST_ITEM.match(prev) \
                and not prev.lstrip().startswith(('|', '#')):
            out.append('')
        out.append(line)
    return '\n'.join(out)


def link_target(href, depth):
    """Link .md trong note → trang HTML trong topics/; đường dẫn tương đối khác → tính lại từ notes/html/…"""
    if re.match(r'^[a-z]+:|^#|^/', href):
        return href
    path, _, anchor = href.partition('#')
    anchor = f'#{anchor}' if anchor else ''
    up = '../' * depth
    if path.endswith('.md'):
        name = Path(path).stem
        if (NOTES / f'{name}.md').exists() or name == 'flashcards':
            return f'{up}topics/{name}.html{anchor}'
    if path.startswith(('docs/', 'plan/', 'progress/', 'exams/')):
        return f'{up}../../{path}{anchor}'  # file nằm ở thư mục khóa (vd PDF Exam Guide trong docs/)
    return f'{up}../{path}{anchor}'  # đường dẫn trong note tính từ notes/


def render(md_text, depth):
    text, blocks = stash_code(md_text)
    md = markdown.Markdown(extensions=['tables', 'sane_lists', 'toc', 'md_in_html'], tab_length=2,
                           extension_configs={'toc': {'slugify': gh_slug, 'toc_depth': '2-4'}})
    text = re.sub(r'<details>', '<details markdown="1">', text)  # đáp án "Tự kiểm tra" cũng là markdown
    body = md.convert(fix_lists(text))
    for n, block in enumerate(blocks):
        body = body.replace(f'<p>@@CODE{n}@@</p>', block).replace(f'@@CODE{n}@@', block)
    body = re.sub(r'href="([^"]+)"', lambda m: f'href="{link_target(html.unescape(m.group(1)), depth)}"', body)
    body = re.sub(r'src="([^"]+)"', lambda m: f'src="{link_target(html.unescape(m.group(1)), depth)}"', body)  # hình minh hoạ
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    return body, md.toc_tokens


SITES = [('docs.claude.com', 'Claude Docs'), ('platform.claude.com', 'Claude Platform'),
         ('code.claude.com', 'Claude Code'), ('docs.anthropic.com', 'Anthropic Docs'),
         ('anthropic.com', 'Anthropic'), ('claude.com', 'Claude'), ('modelcontextprotocol.io', 'MCP'),
         ('github.com/anthropics', 'GitHub Anthropic'), ('owasp.org', 'OWASP'), ('nist.gov', 'NIST'),
         ('opentelemetry.io', 'OpenTelemetry')]


def official_links(md_text):
    """Link trong (các) mục "### 6. <Tài liệu chính thức | Official docs | 公式ドキュメント>" của note → [(tên, url)], bỏ trùng."""
    links = []
    for sec in re.findall(r'(?ms)^### 6\.[^\n]*\n(.*?)(?=^#{1,3} |\Z)', md_text):
        for text, url in re.findall(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', sec):
            item = (re.sub(r'[*`]', '', text).strip(), url)
            if item[1] not in [u for _, u in links]:
                links.append(item)
    return links


def refs_html(md_text):
    links = official_links(md_text)
    if not links:
        return ''
    lis = ''.join(
        f'<li><a href="{html.escape(url)}" target="_blank" rel="noopener">{html.escape(text)}</a> '
        f'<span class="badge">{next((label for host, label in SITES if host in url), "Khác")}</span></li>'
        for text, url in links)
    return f'<details class="toc"><summary data-i18n>🔗 Tài liệu chính thức ({len(links)})</summary><ul>{lis}</ul></details>'


def toc_html(tokens):
    def walk(items):
        if not items:
            return ''
        lis = ''.join(f'<li><a href="#{t["id"]}">{t["name"]}</a>{walk(t["children"])}</li>' for t in items)
        return f'<ul>{lis}</ul>'
    inner = walk(tokens)
    return f'<details class="toc"><summary data-i18n>Mục lục bài</summary>{inner}</details>' if inner else ''


def nav_html(depth, crumbs=''):
    """Thanh điều hướng chung: cổng mọi khóa → lịch / chủ đề / đề thi / flashcards của khóa hiện tại."""
    up = '../' * depth
    return (f'<nav class="top"><a href="{up}../../../index.html">🏠 Tất cả khóa học</a>'
            f'<b>{html.escape(SHORT)}</b>'
            f'<a href="{up}index.html">📅 Lịch</a><a href="{up}index.html#topics">📚 Chủ đề</a>'
            f'<a href="{up}results.html">📊 Kết quả</a><a href="{up}exams.html">📝 Đề thi</a>'
            f'<a href="{up}flashcards.html">🃏 Flashcards</a>'
            + (f'<a href="{up}topics/exam-guide.html">📘 Exam Guide</a>'
               if (COURSE_DIR / 'exam-guide.md').exists() else '')
            + (f'<a href="{up}self-assessment.html">🎯 Tự đánh giá</a><a href="{up}samples.html">🧪 Câu mẫu</a>'
               if (NOTES / 'self-assessment.md').exists() else '')
            + (f'<a href="{up}skilljar.html">🎓 Skilljar</a>' if COURSE_ID in skilljar_courses() else '')
            + f'{crumbs}</nav>')


def skilljar_courses():
    """Id các khóa có path Skilljar trong .claude/skills/skilljar/paths.json (trang skilljar.html)."""
    try:
        return set(skilljar_load()[1])
    except (OSError, ValueError):
        return set()


def page(title, body, depth, crumbs=''):
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{CSS}</style></head><body>'
            f'{nav_html(depth, crumbs)}<main>{body}</main></body></html>')


# ---------- lịch học → tài liệu ----------

def task_list(tasks, done, day=None, states=None):
    """Như scripts/day.ps1: "/hoc X phần N: a; b" → mục "/hoc X phần N" có ý con a, b.
    Có day + states (agenda_status) → mỗi mục là ô tick (lưu progress/agenda.json); mục /quiz, /mock tự tick khi ngày đó có điểm."""
    def fmt(s):
        return tx(s) if not s.startswith('/') else re.sub(
            r'^(\S.*?)( \(.*)?$', lambda m: f'<code>{html.escape(m.group(1))}</code>{html.escape(m.group(2) or "")}', s)

    def box(i):
        if day is None or done:
            return '☑' if done else '☐'
        st = states[i] if states and i < len(states) else ''
        tip = ' title="Tự tick: ngày này đã có điểm"' if st == 'auto' else ''
        return (f'<input type="checkbox" class="ag" data-date="{day}" data-i="{i}"'
                f'{" checked" if st else ""}{" disabled" if st == "auto" else ""}{tip}>')
    lis = ''.join(f'<li><label>{box(i)} {fmt(head)}</label>'
                  + (f'<ul>{"".join(f"<li>{tx(s)}</li>" for s in kids)}</ul>' if kids else '') + '</li>'
                  for i, (head, kids) in enumerate(agenda_items(tasks)))
    return f'<ul class="agenda" data-noi18n>{lis}</ul>'


def note_parts(md_text):
    """Tách note theo heading cấp 2: (phần mở đầu, [(tiêu đề, nội dung)])."""
    chunks = re.split(r'(?m)^(?=## )', md_text)
    pre = chunks[0] if not chunks[0].startswith('## ') else ''
    parts = [(c.split('\n', 1)[0][3:].strip(), c) for c in chunks if c.startswith('## ')]
    return pre, parts


def part_numbers(text):
    nums = set()
    for m in re.finditer(r'(?:phần|part|パート)\s*(\d+(?:\s*(?:\+|và|and|,)\s*\d+)*)', text, re.I):
        nums.update(int(n) for n in re.findall(r'\d+', m.group(1)))
    return nums


def primary_material(row):
    """(slug, md_text, nhãn) của note chính cho buổi học, hoặc None nếu chưa soạn / không có."""
    topic = row['topic']
    if topic == 'Tổng hợp' or row['type'] in ('mock', 'quiz', 'exam', 'setup', 'rest'):
        return None
    s = slug(topic)
    path = NOTES / f'{s}.md'
    if not path.exists():
        return (s, None, None)
    text = path.read_text(encoding='utf-8-sig')
    pre, parts = note_parts(text)
    numbered = {int(m.group(1)): body for title, body in parts if (m := re.search(r'(?:Phần|Part|パート)\s*(\d+)', title, re.I))}
    nums = part_numbers(row['title'] + ' ' + row['tasks'])
    if numbered and len(nums) == 1:
        n = nums.pop()
        if n not in numbered:
            return (s, None, f'Phần {n}')
        return (s, pre + numbered[n], f'Phần {n}')
    return (s, text, None)


def related_notes(row, primary_slug):
    """Note khác được nhắc trong nhiệm vụ: đường dẫn notes/<x>.md, hoặc tên chủ đề ở buổi ôn tổng hợp."""
    found = []
    for name in re.findall(r'notes/([\w-]+)\.md', row['tasks']):
        if (NOTES / f'{name}.md').exists() and name not in found:
            found.append(name)
    if row['topic'] == 'Tổng hợp' or row['type'] in ('review', 'final', 'practice'):
        for topic, _ in TOPICS:
            if topic in row['tasks'] and (NOTES / f'{slug(topic)}.md').exists() and slug(topic) not in found:
                found.append(slug(topic))
    if re.search(r'flashcards', row['tasks']) and 'flashcards' not in found:
        found.append('flashcards')
    return [n for n in found if n != primary_slug]


def related_link(name, row, prefix, groups):
    """Link "Đọc thêm" cho một note liên quan; flashcards → trang ôn tương tác, mở sẵn nhóm nếu lịch có ghi."""
    if name == 'flashcards':
        g = flash_group(row, groups)
        href = f'{prefix}flashcards.html' + (f'#g={quote(g)}' if g else '')
        return f'<a href="{href}">🃏 Flashcards{" " + html.escape(g) if g else ""}</a>'
    return f'<a href="{prefix}topics/{name}.html">{html.escape(topic_title(name))}</a>'


def topic_title(name):
    for topic, _ in TOPICS:
        if slug(topic) == name:
            return topic
    for _, s, title in EXTRA_PAGES:
        if s == name:
            return title
    return name


# ---------- flashcards tương tác ----------

def parse_flashcards():
    """Thẻ trong flashcards.md: nhóm = heading ## (riêng "Chủ đề khác" lấy heading ###)."""
    if not FLASH_SRC.exists():
        return []
    lines = FLASH_SRC.read_text(encoding='utf-8-sig').splitlines()
    cards, group, sub, i = [], '', '', 0

    def inline(text):
        out = markdown.markdown(text, extensions=['nl2br'])
        return re.sub(r'^<p>|</p>$', '', out.strip())
    while i < len(lines):
        line = lines[i]
        if line.startswith('## '):
            group, sub = line[3:].strip(), ''
        elif line.startswith('### '):
            sub = line[4:].strip()
        elif line.startswith('Q:'):
            q, a, i = [line[2:].strip()], [], i + 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(('A:', 'Q:', '#')):
                q.append(lines[i].strip())
                i += 1
            if i < len(lines) and lines[i].startswith('A:'):
                a.append(lines[i][2:].strip())
                i += 1
                while i < len(lines) and lines[i].strip() and not lines[i].startswith(('Q:', '#')):
                    a.append(lines[i].strip())
                    i += 1
            qtext = '\n'.join(q)
            cards.append({'id': hashlib.sha1(qtext.encode('utf-8')).hexdigest()[:12],
                          'group': sub or group, 'q': inline(qtext), 'a': inline('\n'.join(a))})
            continue
        i += 1
    return cards


def flash_group(row, groups):
    """Nhóm flashcard được nhắc trong nhiệm vụ, vd "/hoc flashcards Security" → "Security"."""
    text = row['tasks'].lower()
    for g in sorted(groups, key=len, reverse=True):
        if re.search(r'flashcards?\s+' + re.escape(g.lower()), text):
            return g
    return ''


FLASH_CSS = """
.fc .bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:8px 0}
.fc select,.fc button{font:inherit;padding:6px 12px;border-radius:6px;border:1px solid var(--line);
background:var(--soft);color:var(--fg);cursor:pointer}
.fc button:hover{border-color:var(--accent)}
.fc .progress{height:6px;background:var(--soft);border-radius:3px;overflow:hidden;margin:10px 0}
.fc .progress div{height:100%;width:0;background:var(--accent);transition:width .2s}
.fc .card{border:1px solid var(--line);border-radius:10px;padding:20px 24px;min-height:260px;
box-shadow:0 1px 3px rgba(0,0,0,.08)}
.fc .q{font-size:1.25em;font-weight:600;margin:12px 0 16px}
.fc .a{border-top:2px dashed var(--line);padding-top:14px;margin-top:8px;font-size:1.05em}
.fc textarea{width:100%;min-height:70px;font:inherit;padding:8px 10px;border-radius:6px;
border:1px solid var(--line);background:var(--bg);color:var(--fg)}
.fc .yours{color:var(--muted);font-size:.95em;margin-top:8px;white-space:pre-wrap}
.fc .actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}
.fc button.bad{border-color:var(--bad)}.fc button.warn{border-color:var(--warn)}.fc button.ok{border-color:var(--ok)}
.fc .keys{color:var(--muted);font-size:13px;margin-top:10px}
.fc .review li{margin:10px 0}
"""

FLASH_JS = r"""
const CARDS = JSON.parse(document.getElementById('data').textContent);
const KEY = '__FLASH_KEY__';
let store = {};
try { store = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} };
const $ = id => document.getElementById(id);
const groups = [...new Set(CARDS.map(c => c.group))];
const RANK = {0: 0, undefined: 1, 1: 2, 2: 3};   // chưa nhớ → chưa ôn → một phần → đã nhớ
const MARK = {0: '❌ chưa nhớ', 1: '◐ một phần', 2: '✅ đã nhớ'};
let deck = [], pos = 0, session = [], flipped = false;

function fillGroups() {
  const keep = $('group').value;
  const opt = (v, label, list) => {
    const ok = list.filter(c => (store[c.id] || {}).g === 2).length;
    return `<option value="${v}">${label} (${list.length} thẻ · ✅ ${ok})</option>`;
  };
  $('group').innerHTML = opt('', 'Tất cả nhóm', CARDS) +
    groups.map(g => opt(g, g, CARDS.filter(c => c.group === g))).join('');
  $('group').value = keep;
}
function shuffle(a) {
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}
function build(list) {
  const g = $('group').value;
  deck = shuffle((list || CARDS.filter(c => !g || c.group === g)).slice());
  if ($('weak').checked) deck.sort((x, y) => RANK[(store[x.id] || {}).g] - RANK[(store[y.id] || {}).g]);
  pos = 0; session = [];
  $('done').hidden = true; $('card').hidden = false;
  show();
}
function show() {
  if (pos >= deck.length) return summary();
  const c = deck[pos], st = store[c.id];
  flipped = false;
  $('cgroup').textContent = c.group;
  $('ccount').textContent = `Thẻ ${pos + 1}/${deck.length}`;
  $('cstate').textContent = st ? `Lần trước: ${MARK[st.g]}` : 'Chưa ôn';
  $('q').innerHTML = txt(c).q;
  $('a').innerHTML = txt(c).a; $('a').hidden = true;
  $('guess').value = ''; $('guess').hidden = false; $('yours').hidden = true;
  $('flip').hidden = false; $('grade').hidden = true;
  $('pbar').style.width = `${100 * pos / deck.length}%`;
}
function flip() {
  if (flipped || pos >= deck.length) return;
  flipped = true;
  const g = $('guess').value.trim();
  $('yours').textContent = g ? `Bạn trả lời: ${g}` : '';
  $('yours').hidden = !g; $('guess').hidden = true;
  $('a').hidden = false; $('flip').hidden = true; $('grade').hidden = false;
  $('guess').blur();
}
function grade(g) {
  if (!flipped) return;
  const c = deck[pos], old = store[c.id] || {};
  store[c.id] = {g, t: Date.now(), n: (old.n || 0) + 1};
  save(); session.push({c, g}); pos++; fillGroups(); show();
}
function summary() {
  $('pbar').style.width = '100%';
  $('card').hidden = true; $('done').hidden = false;
  const n = k => session.filter(s => s.g === k).length;
  const total = session.length || 1;
  $('sumline').textContent = `✅ ${n(2)} nhớ · ◐ ${n(1)} một phần · ❌ ${n(0)} chưa nhớ — tỷ lệ nhớ ${Math.round(100 * (n(2) + 0.5 * n(1)) / total)}%`;
  const miss = session.filter(s => s.g < 2);
  $('again').hidden = !miss.length;
  $('review').innerHTML = miss.map(s =>
    `<li><b>${MARK[s.g]}</b> · <span class="badge">${s.c.group}</span><div>${txt(s.c).q}</div><div class="muted">${txt(s.c).a}</div></li>`).join('');
}
// Bản dịch của thẻ (flashcards/i18n): đúng ngôn ngữ giao diện > en > ja > vi
function txt(c) { return window.CCD_PICK ? window.CCD_PICK({...(c.tr || {}), [c.l]: {q: c.q, a: c.a}}) : c; }
window.addEventListener('ccd-lang', () => { const c = deck[pos]; if (!c || $('card').hidden) return; $('q').innerHTML = txt(c).q; $('a').innerHTML = txt(c).a; });
$('flip').onclick = flip;
document.querySelectorAll('#grade button').forEach(b => b.onclick = () => grade(+b.dataset.g));
$('group').onchange = () => { history.replaceState(null, '', $('group').value ? '#g=' + encodeURIComponent($('group').value) : '#'); build(); };
$('weak').onchange = () => build();
$('shuffle').onclick = () => build();
$('again').onclick = () => build(session.filter(s => s.g < 2).map(s => s.c));
$('restart').onclick = () => build();
$('reset').onclick = () => { if (confirm('Xóa toàn bộ tiến độ ôn flashcard đã lưu?')) { store = {}; save(); fillGroups(); build(); } };
document.addEventListener('keydown', e => {
  const typing = document.activeElement === $('guess');
  if (typing) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); flip(); } return; }
  if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); flipped ? null : flip(); }
  else if (flipped && ['1', '2', '3'].includes(e.key)) grade(+e.key - 1);
});
fillGroups();
const want = decodeURIComponent((location.hash.match(/g=([^&]+)/) || [])[1] || '').toLowerCase();
const hit = groups.find(g => g.toLowerCase() === want) || groups.find(g => want && g.toLowerCase().includes(want));
if (hit) $('group').value = hit;
build();
"""


def flashcards_page(cards, have=(), partial=()):
    data = json.dumps(cards, ensure_ascii=False).replace('</', '<\\/')
    body = (f'<div class="fc"><h1>🃏 Flashcards {SHORT}</h1>'
            f'<p class="muted">{len(cards)} thẻ từ <code>flashcards/flashcards.md</code>. '
            f'Tiến độ lưu trong trình duyệt này (localStorage), không ghi vào file.</p>'
            f'<div class="bar"><select id="group"></select>'
            f'<label><input type="checkbox" id="weak" checked> Thẻ chưa thuộc trước</label>'
            f'<button id="shuffle">🔀 Xáo lại</button><button id="reset">Xóa tiến độ</button></div>'
            f'{trbar("flashcards", "flashcards", list(have) + list(partial), partial) if cards else ""}'
            f'<div class="progress"><div id="pbar"></div></div>'
            f'<section id="card" class="card">'
            f'<div class="muted"><span class="badge" id="cgroup"></span> <span id="ccount"></span> · <span id="cstate"></span></div>'
            f'<div id="q" class="q" data-noi18n></div>'
            f'<textarea id="guess" placeholder="Gõ câu trả lời của bạn (không bắt buộc) rồi lật thẻ — Ctrl+Enter"></textarea>'
            f'<div id="yours" class="yours" hidden data-noi18n></div><div id="a" class="a" hidden data-noi18n></div>'
            f'<div class="actions"><button id="flip">Lật thẻ (Space)</button>'
            f'<span id="grade" hidden><button data-g="0" class="bad">❌ Chưa nhớ (1)</button> '
            f'<button data-g="1" class="warn">◐ Một phần (2)</button> '
            f'<button data-g="2" class="ok">✅ Nhớ (3)</button></span></div>'
            f'<div class="keys">Phím tắt: Space/Enter lật thẻ · 1/2/3 tự chấm · trong ô gõ: Ctrl+Enter lật thẻ</div>'
            f'</section>'
            f'<section id="done" class="card" hidden><h2 style="margin-top:0">Hết lượt ôn</h2><p id="sumline"></p>'
            f'<div class="actions"><button id="again">🔁 Ôn lại thẻ chưa nhớ</button><button id="restart">Ôn lại cả nhóm</button></div>'
            f'<ol id="review" class="review" data-noi18n></ol></section></div>'
            f'<script type="application/json" id="data">{data}</script>'
            f'<script>{FLASH_JS.replace("__FLASH_KEY__", f"{COURSE_ID}-flashcards-v1")}</script>')
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Flashcards {SHORT}</title><style>{CSS}{FLASH_CSS}</style></head><body>'
            + nav_html(0, '<a href="topics/flashcards.html">Danh sách thẻ (bản đọc)</a>') +
            f'<main>{body}</main></body></html>')


# ---------- tự đánh giá theo Exam Guide (tương tác) ----------

def guide_skills():
    """{tên skill (lower): (domain, trọng số %, mô tả)} từ exam-guide.md mục 5."""
    path = COURSE_DIR / 'exam-guide.md'
    if not path.exists():
        return {}
    text = path.read_text(encoding='utf-8-sig')
    m = re.search(r'(?ms)^## 5\..*?(?=^## 6\.|\Z)', text)
    out, domain, weight = {}, '', ''
    for line in (m.group(0) if m else '').splitlines():
        d = re.match(r'###\s*Domain\s*\d+\s*:\s*(.+?)\s*\((\d+)%\)', line)
        if d:
            domain, weight = d.group(1), int(d.group(2))
            continue
        s = re.match(r'\*\*(.+?)\*\*\s*[—–-]\s*(.+)', line.strip())
        if s and domain:
            out[s.group(1).strip().lower()] = (domain, weight, s.group(2).strip())
    return out


def parse_self_assessment():
    """Bảng trong notes/self-assessment.md + mô tả skill trong Exam Guide → dữ liệu cho trang chấm, hoặc None."""
    path = NOTES / 'self-assessment.md'
    if not path.exists():
        return None
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    head = next((i for i, l in enumerate(lines) if re.match(r'\|\s*Domain\s*\|\s*Skill\s*\|', l)), None)
    if head is None:
        return None
    cells = lambda l: [c.strip() for c in l.strip().strip('|').split('|')]
    cols = cells(lines[head])
    rounds = cols[2:-1]
    guide = guide_skills()
    skills, code, weight = [], '', ''
    for l in lines[head + 2:]:
        if not l.startswith('|'):
            break
        c = cells(l)
        if len(c) < len(cols):
            c += [''] * (len(cols) - len(c))
        if c[0]:
            code = c[0].split()[0]
            w = re.search(r'(\d+)%', c[0])
            weight = int(w.group(1)) if w else weight
        domain, gw, desc = guide.get(c[1].lower(), ('', weight, ''))
        desc_html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(desc))
        skills.append({'cell': c[0], 'code': code, 'domain': domain, 'weight': gw or weight or 0,
                       'skill': c[1], 'desc': desc_html, 'scores': c[2:2 + len(rounds)], 'note': c[-1]})
    if not skills:
        return None
    first_empty = next((i for i in range(len(rounds)) if any(not s['scores'][i] for s in skills)), len(rounds) - 1)
    intro = '\n'.join(lines[:head]).strip()
    return {'course': COURSE_ID, 'rounds': rounds, 'defaultRound': max(first_empty, 0), 'skills': skills,
            'key': f'{COURSE_ID}-self-assessment-v1', 'intro': intro}


SA_CSS = """
.sa .bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:10px 0}
.sa select,.sa button{font:inherit;padding:6px 12px;border-radius:6px;border:1px solid var(--line);
background:var(--soft);color:var(--fg);cursor:pointer}
.sa button:hover{border-color:var(--accent)}
.sa .sum{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:6px;
background:var(--soft);padding:10px 16px;margin:14px 0}
.sa .dom{margin-top:26px}.sa .dom h2{margin-top:0;font-size:1.25em;display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
.sa .sk{border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:10px 0}
.sa .sk.empty{border-left:4px solid var(--warn)}
.sa .nm{font-weight:600;font-size:1.05em}.sa .desc{color:var(--muted);font-size:.95em;margin:4px 0 8px}
.sa .sc{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.sa .sc button{min-width:44px;padding:4px 10px}
.sa .sc button.on{background:var(--accent);color:#fff;border-color:var(--accent);font-weight:700}
.sa .sc .lbl{color:var(--muted);font-size:13px;margin-left:6px}
.sa input.nt{width:100%;margin-top:8px;font:inherit;font-size:.95em;padding:5px 9px;border-radius:6px;
border:1px solid var(--line);background:var(--bg);color:var(--fg)}
.sa .meter{display:inline-block;width:120px;height:8px;background:var(--line);border-radius:4px;overflow:hidden;vertical-align:middle}
.sa .meter div{height:100%;background:var(--accent)}
.sa .dirty{color:var(--warn);font-weight:600}
.sa .scale td,.sa .scale th{padding:3px 10px;font-size:14px}
"""

SA_JS = r"""
const D = JSON.parse(document.getElementById('sa-data').textContent);
const KEY = D.key;
let store = {};
try { store = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {}
store.scores = store.scores || {}; store.notes = store.notes || {};
const persist = () => { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} };
const $ = id => document.getElementById(id);
const LABEL = {1: 'Chưa nghe tới', 2: 'Biết mang máng', 3: 'Hiểu, chưa tự làm', 4: 'Đã làm, còn tra cứu', 5: 'Thành thạo'};
let round = D.defaultRound;
const rl = r => D.rounds[r];
const fileScore = (s, r) => s.scores[r] || '';
const score = (s, r) => { const v = (store.scores[rl(r)] || {})[s.skill]; return v !== undefined ? String(v) : fileScore(s, r); };
const note = s => store.notes[s.skill] !== undefined ? store.notes[s.skill] : s.note;
const dirty = () => D.skills.some(s => D.rounds.some((_, r) => score(s, r) !== fileScore(s, r)) || note(s) !== s.note);
const esc = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const avg = xs => xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
const setMsg = (t, cls) => { $('msg').textContent = t; $('msg').className = cls || 'muted'; };

function domains() {
  const out = [];
  D.skills.forEach((s, i) => {
    let d = out[out.length - 1];
    if (!d || d.code !== s.code) out.push(d = {code: s.code, name: s.domain, weight: s.weight, items: []});
    d.items.push(i);
  });
  return out;
}
function meter(v) { return `<span class="meter"><div style="width:${v === null ? 0 : 100 * v / 5}%"></div></span>`; }

function render() {
  $('round').innerHTML = D.rounds.map((r, i) => `<option value="${i}">Lần ${i + 1} · ${esc(r)}</option>`).join('');
  $('round').value = round;
  $('list').innerHTML = domains().map(d => {
    const a = avg(d.items.map(i => +score(D.skills[i], round)).filter(Boolean));
    return `<section class="dom"><h2><span class="badge">${esc(d.code)}</span> ${esc(d.name || d.code)}
      <span class="muted">${d.weight}%</span> ${meter(a)} <span class="muted">${a === null ? '—' : a.toFixed(1) + '/5'}</span></h2>` +
      d.items.map(i => {
        const s = D.skills[i], v = score(s, round);
        const prev = round > 0 && score(s, round - 1) ? `<span class="muted"> · lần trước: ${esc(score(s, round - 1))}</span>` : '';
        return `<div class="sk${v ? '' : ' empty'}" data-i="${i}"><div class="nm">${esc(s.skill)}${prev}</div>
          <div class="desc">${s.desc}</div>
          <div class="sc">${[1, 2, 3, 4, 5].map(n => `<button data-v="${n}" title="${LABEL[n]}" class="${v === String(n) ? 'on' : ''}">${n}</button>`).join('')}
          <span class="lbl">${v ? esc(LABEL[v] || '') : 'chưa chấm'}</span></div>
          <input class="nt" placeholder="Ghi chú (vd: đã làm gì, còn hổng chỗ nào)" value="${esc(note(s))}"></div>`;
      }).join('') + '</section>';
  }).join('');
  summary();
}

function summary() {
  const scored = D.skills.filter(s => score(s, round)).length;
  let wsum = 0, wavg = 0;
  domains().forEach(d => {
    const a = avg(d.items.map(i => +score(D.skills[i], round)).filter(Boolean));
    if (a !== null) { wsum += d.weight; wavg += d.weight * a; }
  });
  const weak = D.skills.filter(s => +score(s, round) && +score(s, round) <= 2)
    .sort((x, y) => y.weight - x.weight || +score(x, round) - +score(y, round));
  const strong = D.skills.filter(s => +score(s, round) >= 4);
  $('sum').innerHTML =
    `<div><b>Lần ${round + 1} (${esc(rl(round))}):</b> đã chấm ${scored}/${D.skills.length} skill · ` +
    `trung bình theo trọng số domain: <b>${wsum ? (wavg / wsum).toFixed(2) : '—'}/5</b> ${meter(wsum ? wavg / wsum : null)}</div>` +
    (weak.length ? `<div style="margin-top:6px">⚠️ <b>Ưu tiên ôn</b> (≤ 2, xếp theo trọng số): ` +
      weak.map(s => `<span class="badge">${esc(s.code)} ${s.weight}%</span> ${esc(s.skill)} (${score(s, round)})`).join(' · ') + '</div>' : '') +
    (strong.length ? `<div style="margin-top:6px">💪 Mạnh (≥ 4): ${strong.map(s => esc(s.skill)).join(' · ')}</div>` : '') +
    `<div style="margin-top:6px" class="${dirty() ? 'dirty' : 'muted'}">${dirty()
      ? '● Có điểm chưa lưu vào notes/self-assessment.md.' : '✓ Khớp với notes/self-assessment.md.'}</div>`;
}

const mergedScores = () => Object.fromEntries(D.rounds.map((r, i) => [r, Object.fromEntries(D.skills.map(s => [s.skill, score(s, i)]))]));
const mergedNotes = () => Object.fromEntries(D.skills.map(s => [s.skill, note(s)]));

let timer = null, saving = false, again = false;
async function save() {
  if (!Saver.HTTP || !dirty()) return;
  if (saving) { again = true; return; }
  saving = true;
  const snap = {scores: mergedScores(), notes: mergedNotes()};
  try {
    await Saver.post('self-assessment', snap);
    D.skills.forEach(s => { s.scores = D.rounds.map(r => snap.scores[r][s.skill]); s.note = snap.notes[s.skill]; });
    for (const [r, m] of Object.entries(store.scores)) for (const k of Object.keys(m)) {      // bỏ phần đã khớp file
      const s = D.skills.find(x => x.skill === k); if (s && String(m[k]) === s.scores[D.rounds.indexOf(r)]) delete m[k];
    }
    for (const k of Object.keys(store.notes)) { const s = D.skills.find(x => x.skill === k); if (s && store.notes[k] === s.note) delete store.notes[k]; }
    persist();
    setMsg(`✓ Đã lưu vào courses/${D.course}/notes/self-assessment.md lúc ${new Date().toLocaleTimeString()}`, 'ok');
  } catch (e) {
    setMsg(`Chưa lưu được (${e.message}) — điểm vẫn giữ trong trình duyệt, sẽ thử lại ở lần chấm tiếp.`, 'bad');
  } finally {
    saving = false; summary();
    if (again) { again = false; save(); }
  }
}
function changed() { persist(); clearTimeout(timer); timer = setTimeout(save, 500); }

$('list').addEventListener('click', e => {
  const b = e.target.closest('button[data-v]'); if (!b) return;
  const s = D.skills[+b.closest('.sk').dataset.i];
  const r = rl(round); store.scores[r] = store.scores[r] || {};
  store.scores[r][s.skill] = score(s, round) === b.dataset.v ? '' : b.dataset.v;
  changed(); render();
});
$('list').addEventListener('input', e => {
  if (!e.target.classList.contains('nt')) return;
  store.notes[D.skills[+e.target.closest('.sk').dataset.i].skill] = e.target.value;
  changed(); summary();
});
$('round').onchange = () => { round = +$('round').value; render(); };
$('reset').onclick = () => {
  if (confirm('Bỏ mọi điểm/ghi chú chưa lưu và nạp lại từ notes/self-assessment.md?')) { store = {scores: {}, notes: {}}; persist(); render(); }
};

const carried = Saver.takeCarry();
if (carried) {
  for (const [r, m] of Object.entries(carried.scores || {})) store.scores[r] = Object.assign(store.scores[r] || {}, m);
  Object.assign(store.notes, carried.notes || {}); persist();
}
render();
Saver.start(() => dirty() ? {scores: store.scores, notes: store.notes} : null, setMsg, 'chấm tới đâu tự lưu tới đó').then(ok => { if (ok) save(); });
"""


SAVER_JS = r"""
// ---- Lưu vào file qua server cục bộ: scripts/notes_server.py (hook SessionStart của Claude Code tự bật) ----
const Saver = (() => {
  const HTTP = location.protocol === 'http:' && /^(127\.0\.0\.1|localhost)$/.test(location.hostname);
  const PORTS = [8765, 8766, 8767, 8768, 8769];
  async function ping(base) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), 800);
    try { const j = await (await fetch(base + '/api/ping', {signal: c.signal, cache: 'no-store'})).json(); return j.app === 'ccd-notes' ? j : null; }
    catch (e) { return null; } finally { clearTimeout(t); }
  }
  async function post(kind, body) {
    const r = await fetch(`/api/${encodeURIComponent(D.course)}/${kind}`,
      {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    let j = {}; try { j = await r.json(); } catch (e) {}
    if (!r.ok || !j.ok) throw new Error(j.error || `HTTP ${r.status}`);
    return j;
  }
  // Mở trực tiếp từ file → tìm server; thấy thì chuyển sang http, mang theo bài đang làm (#carry=…)
  async function hop(carry) {
    for (const p of PORTS) {
      if (await ping(`http://127.0.0.1:${p}`)) {
        const c = carry && carry();
        location.replace(`http://127.0.0.1:${p}/${D.page}` + (c ? '#carry=' + encodeURIComponent(JSON.stringify(c)) : ''));
        return true;
      }
    }
    return false;
  }
  function takeCarry() {
    const m = location.hash.match(/carry=([^&]+)/); if (!m) return null;
    history.replaceState(null, '', location.pathname);
    try { return JSON.parse(decodeURIComponent(m[1])); } catch (e) { return null; }
  }
  // Trả true nếu trang đang ở chế độ lưu (http); nếu mở từ file thì tìm server và thử lại mỗi 5 giây
  async function start(carry, setMsg, readyText) {
    if (HTTP) {
      const ok = await ping('');
      setMsg(ok ? `💾 Chế độ lưu đang bật — ${readyText}.` : 'Không kết nối được server lưu — mở lại phiên Claude Code trong dự án rồi tải lại trang.', ok ? 'muted' : 'bad');
      return !!ok;
    }
    setMsg('Đang tìm chế độ lưu…');
    if (await hop(carry)) return false;
    setMsg('Chưa bật chế độ lưu — mở một phiên Claude Code trong thư mục dự án (tự bật), trang sẽ tự chuyển sang. ' +
           'Bài đang làm vẫn được giữ trong trình duyệt.', 'warn');
    const iv = setInterval(async () => { if (await hop(carry)) clearInterval(iv); }, 5000);
    return false;
  }
  return {HTTP, post, takeCarry, start};
})();
"""

SP_CSS = """
.sp .q{border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:16px 0}
.sp .q h2{margin:0 0 8px;font-size:1.05em;border:0}
.sp .opt{display:flex;gap:10px;align-items:flex-start;border:1px solid var(--line);border-radius:8px;
padding:8px 12px;margin:8px 0;cursor:pointer}
.sp .opt:hover{border-color:var(--accent)}
.sp .opt input{margin-top:5px}.sp .opt b{min-width:1.2em}
.sp .opt.pick{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 8%,transparent)}
.sp .opt.right{border-color:var(--ok);background:color-mix(in srgb,var(--ok) 12%,transparent)}
.sp .opt.wrong{border-color:var(--bad);background:color-mix(in srgb,var(--bad) 10%,transparent)}
.sp .why{border-top:2px dashed var(--line);margin-top:10px;padding-top:10px}
.sp .bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:10px 0}
.sp button{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid var(--line);background:var(--soft);color:var(--fg);cursor:pointer}
.sp button:hover{border-color:var(--accent)}
.sp .sum{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:6px;background:var(--soft);padding:10px 16px;margin:14px 0}
.sp .timer{font-variant-numeric:tabular-nums;color:var(--muted)}
"""

SP_JS = r"""
const D = JSON.parse(document.getElementById('sp-data').textContent);
const KEY = D.key;
const $ = id => document.getElementById(id);
const fresh = () => ({ans: {}, guess: {}, start: Date.now(), done: null, saved: false});
let st = fresh();
try { st = Object.assign(fresh(), JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
const persist = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {} };
const setMsg = (t, cls) => { $('msg').textContent = t; $('msg').className = cls || 'muted'; };
const mmss = s => `${Math.floor(s / 60)} phút ${String(s % 60).padStart(2, '0')} giây`;

function render() {
  const done = st.done;
  $('list').innerHTML = D.samples.map(s => {
    const multi = s.answer.length > 1, pick = st.ans[s.n] || [];
    const r = done && done.results.find(x => x.n === s.n);
    const opts = s.options.map(([L, h]) => {
      const cls = done ? (s.answer.includes(L) ? 'right' : pick.includes(L) ? 'wrong' : '') : (pick.includes(L) ? 'pick' : '');
      return `<label class="opt ${cls}"><input type="${multi ? 'checkbox' : 'radio'}" name="q${s.n}" value="${L}"
        ${pick.includes(L) ? 'checked' : ''} ${done ? 'disabled' : ''}><b>${L}.</b><span>${h}</span></label>`;
    }).join('');
    return `<section class="q" data-n="${s.n}"><h2><span class="badge">${s.code}</span> ${s.header}
      ${r ? (r.ok ? '<span class="ok">✅ Đúng</span>' : '<span class="bad">❌ Sai</span>') : ''}</h2>
      ${multi ? `<p class="muted">Chọn ${s.answer.length} đáp án.</p>` : ''}${s.question}${opts}
      <label class="muted"><input type="checkbox" class="guess" ${st.guess[s.n] ? 'checked' : ''} ${done ? 'disabled' : ''}> Đoán (?)</label>
      ${done ? `<div class="why"><b>Đáp án ${s.answer.join(', ')}.</b> ${s.why}</div>` : ''}</section>`;
  }).join('');
  $('submit').hidden = !!done; $('again').hidden = !done;
  $('savebtn').hidden = !(done && !st.saved && Saver.HTTP);
  $('sum').hidden = !done;
  if (done) {
    const c = done.results.filter(r => r.ok).length;
    $('sum').innerHTML = `<b>Kết quả ${done.date}:</b> ${c}/${done.results.length} đúng · ${mmss(done.seconds)}` +
      (st.saved ? ' · ✓ đã lưu vào <code>notes/self-assessment.md</code>' + (c < done.results.length ? ' và <code>notes/traps.md</code>' : '')
                : ' · <span class="dirty">chưa lưu vào file</span>');
  }
}
function tick() { if (!st.done) $('timer').textContent = '⏱ ' + mmss(Math.round((Date.now() - st.start) / 1000)); }

let saving = false;
async function saveResult() {
  if (!Saver.HTTP || !st.done || st.saved || saving) return;
  saving = true; $('savebtn').disabled = true;
  try {
    const j = await Saver.post('samples', {done: st.done});
    st.saved = true; persist();
    setMsg(`✓ Đã lưu: ${j.correct}/${j.total} đúng → notes/self-assessment.md` + (j.traps ? `, ${j.traps} dòng vào notes/traps.md` : ''), 'ok');
  } catch (e) {
    setMsg(`Chưa lưu được (${e.message}) — bấm “💾 Lưu kết quả” để thử lại.`, 'bad');
  } finally {
    saving = false; $('savebtn').disabled = false; render();
  }
}

$('list').addEventListener('change', e => {
  const q = e.target.closest('.q'); if (!q || st.done) return;
  const n = +q.dataset.n;
  if (e.target.classList.contains('guess')) st.guess[n] = e.target.checked;
  else st.ans[n] = [...q.querySelectorAll('input[name^=q]:checked')].map(x => x.value);
  persist(); render();
});
$('submit').onclick = () => {
  const miss = D.samples.filter(s => !(st.ans[s.n] || []).length).length;
  if (miss && !confirm(`Còn ${miss} câu chưa chọn. Vẫn nộp?`)) return;
  st.done = {date: new Date().toLocaleDateString('sv-SE'), seconds: Math.round((Date.now() - st.start) / 1000),
    results: D.samples.map(s => {
      const choice = (st.ans[s.n] || []).slice().sort();
      return {n: s.n, choice, guess: !!st.guess[s.n], ok: choice.length > 0 && choice.join() === s.answer.slice().sort().join()};
    })};
  st.saved = false; persist(); render(); window.scrollTo({top: 0, behavior: 'smooth'});
  saveResult();
};
$('savebtn').onclick = saveResult;
$('again').onclick = () => { if (confirm('Làm lại từ đầu? Kết quả đã lưu vẫn giữ trong file.')) { st = fresh(); persist(); render(); } };

const carried = Saver.takeCarry();
if (carried) { st = Object.assign(fresh(), carried); persist(); }
render(); tick(); setInterval(tick, 1000);
Saver.start(() => st, setMsg, 'nộp bài là tự lưu kết quả').then(ok => { if (ok) saveResult(); });
"""


def inline_md(text):
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(text))


def page_url(name):
    """Đường dẫn trang tính từ thư mục courses/ (server cục bộ phục vụ thư mục này)."""
    return f'{OUT.relative_to(ROOT / "courses").as_posix()}/{name}'


def samples_page(samples):
    data = {'course': COURSE_ID, 'key': f'{COURSE_ID}-samples-v1', 'page': page_url('samples.html'), 'samples': [
        {'n': s['n'], 'code': s['code'], 'header': html.escape(s['header']), 'question': render(s['question'], 0)[0],
         'options': [[L, inline_md(o)] for L, o in s['options']], 'answer': s['answer'],
         'why': inline_md(s['rationale'])} for s in samples]}
    blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    body = (f'<div class="sp"><h1>🧪 Câu mẫu Exam Guide mục 7 · {SHORT}</h1>'
            f'<p>{len(samples)} câu mẫu chính thức từ <a href="topics/exam-guide.html">Exam Guide</a>. Chọn đáp án (đánh dấu '
            f'<b>Đoán</b> nếu không chắc) rồi <b>Nộp bài</b>: trang chấm, hiện giải thích, và tự lưu kết quả vào '
            f'<code>notes/self-assessment.md</code> (mục “Câu mẫu Exam Guide mục 7”), câu sai vào <code>notes/traps.md</code>.</p>'
            f'<div class="bar"><span id="timer" class="timer"></span>'
            f'<button id="submit">📨 Nộp bài</button><button id="savebtn" hidden>💾 Lưu kết quả</button>'
            f'<button id="again" hidden>🔁 Làm lại</button></div>'
            f'<div id="msg" class="muted"></div><div id="sum" class="sum" hidden></div><div id="list"></div>'
            f'</div><script type="application/json" id="sp-data">{blob}</script><script>{SAVER_JS}{SP_JS}</script>')
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Câu mẫu {SHORT}</title><style>{CSS}{SP_CSS}</style></head><body>'
            + nav_html(0) + f'<main>{body}</main></body></html>')


def self_assessment_page(sa):
    data = json.dumps({**{k: v for k, v in sa.items() if k != 'intro'}, 'page': page_url('self-assessment.html')},
                      ensure_ascii=False).replace('</', '<\\/')
    intro, _ = render(sa['intro'], 0) if sa['intro'] else ('', None)
    scale = ''.join(f'<tr><th>{n}</th><td>{t}</td></tr>' for n, t in
                    [(1, 'Chưa nghe tới'), (2, 'Có nghe, biết mang máng'), (3, 'Hiểu nhưng chưa tự làm'),
                     (4, 'Đã làm vài lần, còn phải tra cứu'), (5, 'Thành thạo trong dự án thật')])
    body = (f'<div class="sa">{intro}'
            f'<p>Mô tả mỗi skill lấy nguyên văn từ <a href="topics/exam-guide.html">Exam Guide</a> mục 5 · '
            f'chấm xong thì sang <a href="samples.html">🧪 Câu mẫu mục 7</a>. '
            f'Câu tự hỏi: <i>“Nếu đề đưa một trace / đoạn code lỗi thuộc skill này, tôi có chỉ ra lỗi và cách sửa không?”</i></p>'
            f'<table class="scale">{scale}</table>'
            f'<div class="bar"><select id="round"></select><button id="reset">Nạp lại từ file</button></div>'
            f'<div id="msg" class="muted"></div>'
            f'<div id="sum" class="sum"></div><div id="list"></div>'
            f'<p class="muted">Chấm tới đâu tự lưu tới đó vào <code>courses/{COURSE_ID}/notes/self-assessment.md</code> '
            f'qua server cục bộ (<code>scripts/notes_server.py</code>) mà Claude Code tự bật khi mở phiên.</p>'
            f'</div><script type="application/json" id="sa-data">{data}</script><script>{SAVER_JS}{SA_JS}</script>')
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Tự đánh giá {SHORT}</title><style>{CSS}{SA_CSS}</style></head><body>'
            + nav_html(0, '<a href="topics/self-assessment.html">Bảng (bản đọc)</a>') +
            f'<main>{body}</main></body></html>')


# ---------- build ----------

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    add_course_arg(ap)
    ap.add_argument('--portal', action='store_true', help='chỉ xuất lại cổng courses/index.html')
    args = ap.parse_args()
    for course in ([] if args.portal else selected_courses(args)):
        use_course(course)
        build_course()
    write_portal()
    write_i18n_asset()
    inject_i18n()


# ---------- ngôn ngữ giao diện (switch 🌐) và bản dịch nội dung ----------
# Trang xuất bằng tiếng Việt (chuỗi gốc); courses/assets/i18n.js đổi chữ giao diện sang ja / en theo scripts/i18n_ui.json
# (khóa = chuỗi tiếng Việt, {0} {1} = phần thay đổi). Vùng nội dung (bài học, đề, thẻ, output của Claude) có data-noi18n.
# Nội dung có nhiều bản: <div class="lvs"><div class="lv" data-l="vi">…</div><div class="lv" data-l="ja">…</div></div>;
# i18n.js hiện đúng ngôn ngữ đang chọn > en > ja > vi, thiếu bản thì thanh .trbar hiện nút 🌐 Dịch (job translate).

I18N_DICT = ROOT / 'scripts' / 'i18n_ui.json'
ASSET_DIR = ROOT / 'courses' / 'assets'


def versions(target, ref, src):
    """({ngôn ngữ: nội dung} gồm bản gốc + bản dịch, [ngôn ngữ có bản dịch cũ hơn bản gốc])."""
    orig = source_lang(COURSE.languages, target, ref)
    out, stale = {orig: src.read_text(encoding='utf-8-sig')}, []
    for lang in UI_LANGS:
        if lang == orig:
            continue
        p = translation_file(COURSE_DIR, target, ref, lang)
        if p.exists():
            out[lang] = p.read_text(encoding='utf-8-sig')
            if target == 'note' and p.stat().st_mtime < src.stat().st_mtime:
                stale.append(lang)
    return out, stale


def lv_block(parts, tag='div'):
    """Các bản ngôn ngữ của cùng một nội dung; i18n.js chỉ hiện một bản."""
    if len(parts) == 1:
        (lang, body), = parts.items()
        return f'<{tag} class="lvs"><{tag} class="lv" data-l="{lang}" data-noi18n>{body}</{tag}></{tag}>'
    return (f'<{tag} class="lvs">' + ''.join(f'<{tag} class="lv" data-l="{lang}" data-noi18n>{body}</{tag}>'
                                          for lang, body in parts.items()) + f'</{tag}>')


def trbar(target, ref, have, stale=()):
    """Thanh 🌐 Dịch: hiện khi ngôn ngữ đang chọn chưa có bản (hoặc bản dịch đã cũ)."""
    return (f'<div class="trbar" hidden data-noi18n data-course="{COURSE_ID}" data-target="{target}" data-ref="{ref}" '
            f'data-have="{",".join(have)}" data-stale="{",".join(stale)}"></div>')


SCHED = ('vi', {})   # (ngôn ngữ gốc của lịch, {ngôn ngữ: {chuỗi gốc: bản dịch}}) của khóa đang xuất


def tx(s, sched=None):
    """Chuỗi của lịch (tiêu đề buổi, mục agenda) kèm các bản dịch plan/i18n/schedule.<lang>.json (nếu có)."""
    src, maps = sched or SCHED
    s = s or ''
    vers = {lang: m[s.strip()] for lang, m in maps.items() if s.strip() in m}
    if not vers:
        return f'<span data-noi18n>{html.escape(s)}</span>'
    return lv_block({src: html.escape(s), **{lang: html.escape(v) for lang, v in vers.items()}}, 'span')


def schedule_trbar():
    """Trang khóa: 🌐 Dịch lịch (tiêu đề buổi, agenda) sang ngôn ngữ giao diện; thiếu chuỗi (lịch mới) → dịch phần thiếu."""
    src, maps = SCHED
    need = schedule_strings(COURSE_DIR)
    if not need:
        return ''
    full = [lang for lang, m in maps.items() if all(x in m for x in need)]
    part = [lang for lang, m in maps.items() if m and lang not in full]
    return trbar('schedule', 'schedule', [src] + full + part, part)


def pick_part(text, row):
    """Phần của note dùng cho buổi học (theo "Phần N" / "Part N" / "パート N"); None nếu bản này không có phần đó."""
    pre, parts = note_parts(text)
    numbered = {int(m.group(1)): body for title, body in parts if (m := re.search(r'(?:Phần|Part|パート)\s*(\d+)', title, re.I))}
    nums = part_numbers(row['title'] + ' ' + row['tasks'])
    if numbered and len(nums) == 1:
        n = nums.pop()
        return pre + numbered[n] if n in numbered else None
    return text


def note_content(target, ref, src, row=None):
    """trbar + các bản ngôn ngữ (tài liệu chính thức, mục lục, nội dung) của một note."""
    vers, stale = versions(target, ref, src)
    parts = {}
    for lang, text in vers.items():
        if row is not None:
            text = pick_part(text, row)
            if text is None:
                continue
        body, toc = render(text, 1)
        parts[lang] = refs_html(text) + toc_html(toc) + body
    return trbar(target, ref, list(parts), stale) + lv_block(parts)


def flashcard_translations():
    """{ngôn ngữ: {id thẻ: {q, a}}} từ flashcards/i18n/flashcards.<lang>.md (dòng <!-- id:... --> trước mỗi thẻ)."""
    out = {}
    orig = source_lang(COURSE.languages, 'flashcards', 'flashcards')
    for lang in UI_LANGS:
        p = translation_file(COURSE_DIR, 'flashcards', 'flashcards', lang)
        if lang == orig or not p.exists():
            continue
        lines, cur, i, found = p.read_text(encoding='utf-8-sig').splitlines(), None, 0, {}
        while i < len(lines):
            m = re.match(r'<!--\s*id:([0-9a-f]+)\s*-->', lines[i].strip())
            if m:
                cur = m.group(1)
            elif lines[i].startswith('Q:') and cur:
                q, a, i = [lines[i][2:].strip()], [], i + 1
                while i < len(lines) and lines[i].strip() and not lines[i].startswith(('A:', 'Q:', '#', '<!--')):
                    q.append(lines[i].strip())
                    i += 1
                if i < len(lines) and lines[i].startswith('A:'):
                    a.append(lines[i][2:].strip())
                    i += 1
                    while i < len(lines) and lines[i].strip() and not lines[i].startswith(('Q:', '#', '<!--')):
                        a.append(lines[i].strip())
                        i += 1
                found[cur] = {'q': md_inline('\n'.join(q)), 'a': md_inline('\n'.join(a))}
                cur = None
                continue
            i += 1
        out[lang] = found
    return out


def md_inline(text):
    out = markdown.markdown(text, extensions=['nl2br'])
    return re.sub(r'^<p>|</p>$', '', out.strip())


def write_i18n_asset():
    """courses/assets/i18n.js: từ điển giao diện + runtime đổi ngôn ngữ (mặc định = learner.json → learner.ui_lang)."""
    try:
        data = json.loads(I18N_DICT.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        data = {}
    data = {k: v for k, v in data.items() if not k.startswith('_')}
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.dumps({'def': ui_lang(), 'dict': data}, ensure_ascii=False, separators=(',', ':'))
    (ASSET_DIR / 'i18n.js').write_text(f'window.CCD_I18N={cfg};\n{I18N_JS}', encoding='utf-8')


I18N_HEAD = ('<script>document.documentElement.classList.add("i18n-wait");setTimeout(function(){'
             'document.documentElement.classList.remove("i18n-wait")},1500)</script>'
             '<style>html.i18n-wait body{visibility:hidden}</style>')


def inject_i18n():
    """Gắn i18n.js vào mọi trang HTML đã xuất (cổng + trang các khóa)."""
    pages = [ROOT / 'courses' / 'index.html'] + sorted((ROOT / 'courses').glob('*/notes/html/**/*.html'))
    for p in pages:
        if not p.exists():
            continue
        t = p.read_text(encoding='utf-8')
        if 'ccd-i18n' in t or '<head>' not in t or '</body>' not in t:
            continue
        rel = os.path.relpath(ASSET_DIR / 'i18n.js', p.parent).replace(os.sep, '/')
        t = t.replace('<head>', '<head>' + I18N_HEAD, 1)
        i = t.rfind('</body>')
        t = t[:i] + f'<script id="ccd-i18n" src="{rel}"></script>' + t[i:]
        p.write_text(t, encoding='utf-8')


I18N_JS = r"""
(() => {
const C = window.CCD_I18N || {def: 'ja', dict: {}};
const NAMES = {ja: '日本語', en: 'English', vi: 'Tiếng Việt'};
const ORDER = ['en', 'ja', 'vi'];
const KEY = 'ccd-ui-lang';
let lang = C.def;
try { lang = localStorage.getItem(KEY) || C.def; } catch (e) {}
if (!NAMES[lang]) lang = 'ja';
window.CCD_LANG = lang;
const exact = {}, pats = [];
const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
for (const [k, v] of Object.entries(C.dict)) {
  if (!/\{\d+\}/.test(k)) { exact[k] = v; continue; }
  const ph = k.match(/\{\d+\}/g);
  if (new Set(ph).size !== ph.length) continue;   // {n} lặp lại: bỏ
  const names = [];
  const re = new RegExp('^' + k.split(/(\{\d+\})/).map(p => {
    const m = p.match(/^\{(\d+)\}$/);
    if (m) { names.push(m[1]); return '([^·—]+?)'; }   // phần thay đổi không vượt qua dấu · —
    return esc(p);
  }).join('') + '$');
  pats.push({re, names, v, w: k.replace(/\{\d+\}/g, '').length});
}
pats.sort((a, b) => b.w - a.w);
function tr(s, L = lang) {
  if (L === 'vi' || !s) return s;
  const m = String(s).match(/^(\s*)([\s\S]*?)(\s*)$/), core = m[2];
  if (!core || !/[A-Za-zÀ-ỹ]/.test(core)) return s;
  let out = exact[core] && exact[core][L];
  if (!out) for (const p of pats) {
    const r = core.match(p.re);
    if (r && p.v[L]) {
      out = p.v[L].replace(/\{(\d+)\}/g, (_, i) => { const j = p.names.indexOf(i); return j >= 0 ? tr(r[j + 1], L) : ''; });
      break;
    }
  }
  if (!out) {   // bỏ dấu câu ở hai đầu ("Trạng thái:", "· chưa soạn", "Không có nợ bài.") rồi thử lại
    const q = core.match(/^([·—:;,.\s]*)([\s\S]*?)([·—:;,.…\s]*)$/);
    if (q[2] && q[2] !== core) {
      const x = tr(q[2], L);
      if (x !== q[2]) out = (L === 'ja' ? q[1].replace(/\.\s*$/, '。') : q[1]) + x + (L === 'ja' ? q[3].replace(/^\./, '。').replace(/:/, '：') : q[3]);
    }
  }
  if (!out) {   // "12 thẻ", "3 buổi": số + chữ
    const q = core.match(/^([\d.,/%]+)\s+([\s\S]+)$/);
    if (q) { const x = tr(q[2], L); if (x !== q[2]) out = q[1] + ' ' + x; }
  }
  if (!out) for (const sep of [' · ', ' — ']) {   // chuỗi ghép: dịch từng đoạn
    if (!core.includes(sep)) continue;
    const parts = core.split(sep), done = parts.map(x => tr(x, L));
    if (done.some((x, i) => x !== parts[i])) { out = done.join(sep); break; }
  }
  return out ? m[1] + out + m[3] : s;
}
const trm = s => String(s).split('\n').map(x => tr(x)).join('\n');
window.CCD_TR = tr;
const orig = new WeakMap();
const skipped = el => { const s = el.closest('[data-noi18n],[data-i18n],script,style,textarea,code,pre,kbd'); return s && !s.hasAttribute('data-i18n'); };
function doText(n) {
  const p = n.parentElement;
  if (!p || skipped(p)) return;
  if (!orig.has(n)) orig.set(n, n.nodeValue);
  const v = tr(orig.get(n));
  if (n.nodeValue !== v) n.nodeValue = v;
}
const ATTRS = ['title', 'placeholder', 'aria-label'];
function doEl(el) {
  if (!ATTRS.some(a => el.hasAttribute(a)) || skipped(el)) return;
  for (const a of ATTRS) {
    if (!el.hasAttribute(a)) continue;
    const k = 'i18nO' + a.replace('-', '');
    if (!(k in el.dataset)) el.dataset[k] = el.getAttribute(a);
    el.setAttribute(a, tr(el.dataset[k]));
  }
}
function walk(root) {
  if (!root) return;
  if (root.nodeType === 3) return doText(root);
  if (root.nodeType !== 1) return;
  doEl(root);
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
  for (let n = w.nextNode(); n; n = w.nextNode()) n.nodeType === 3 ? doText(n) : doEl(n);
}
const pickLang = have => have.includes(lang) ? lang : (ORDER.find(l => have.includes(l)) || have[0]);
window.CCD_PICK = map => map[pickLang(Object.keys(map))];
function versions() {
  document.querySelectorAll('.lvs').forEach(box => {
    const kids = [...box.children].filter(c => c.dataset && c.dataset.l);
    const L = pickLang(kids.map(c => c.dataset.l));
    kids.forEach(c => { c.hidden = c.dataset.l !== L; });
  });
}
const TXT = {
  ja: {miss: L => `日本語版はまだありません（${NAMES[L]}で表示中）。`, stale: '日本語訳は原文の更新前のものです。',
       go: '🌐 日本語に翻訳', redo: '🌐 再翻訳', part: 'まだ日本語に翻訳されていない部分があります。', more: '🌐 残りを翻訳', run: '⏳ 翻訳中…（数分）', fail: '翻訳できませんでした: ',
       ask: 'Claude Code に日本語へ翻訳させますか？\nバックグラウンドで数分かかり、Claude Code の利用枠を使います。',
       need: 'ローカルサーバー（保存モード）が必要です。プロジェクトで Claude Code のセッションを開いてください。'},
  en: {miss: L => `No English version yet (showing ${NAMES[L]}).`, stale: 'The English translation is older than the original.',
       go: '🌐 Translate into English', redo: '🌐 Translate again', part: 'Some parts are not in English yet.', more: '🌐 Translate the rest', run: '⏳ Translating… (a few minutes)', fail: 'Translation failed: ',
       ask: 'Ask Claude Code to translate this into English?\nRuns in the background for a few minutes and uses your Claude Code quota.',
       need: 'The local server (save mode) is required — open a Claude Code session in the project.'},
  vi: {miss: L => `Chưa có bản tiếng Việt (đang hiện bản ${NAMES[L]}).`, stale: 'Bản tiếng Việt cũ hơn bản gốc.',
       go: '🌐 Dịch sang tiếng Việt', redo: '🌐 Dịch lại', part: 'Còn phần chưa có bản tiếng Việt.', more: '🌐 Dịch phần còn thiếu', run: '⏳ Đang dịch… (vài phút)', fail: 'Không dịch được: ',
       ask: 'Nhờ Claude Code dịch sang tiếng Việt?\nChạy ngầm vài phút, dùng hạn mức Claude Code của bạn.',
       need: 'Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.'},
};
const HTTP = location.protocol === 'http:' && /^(127\.0\.0\.1|localhost)$/.test(location.hostname);
const jobKey = b => `${b.dataset.target}-${b.dataset.ref}-${lang}`;
async function jobState(b) {
  const j = await (await fetch(`/api/${encodeURIComponent(b.dataset.course)}/job`, {cache: 'no-store'})).json();
  return (j.jobs || []).find(x => x.kind === 'translate' && x.key === jobKey(b));
}
function watch(b, btn) {
  const T = TXT[lang];
  btn.disabled = true; btn.textContent = T.run;
  const iv = setInterval(async () => {
    let job; try { job = await jobState(b); } catch (e) { return; }
    if (!job || job.state === 'running') return;
    clearInterval(iv);
    if (job.state === 'done') location.reload();
    else { _alert(T.fail + (job.error || '')); btn.disabled = false; btn.textContent = T.go; }
  }, 5000);
}
async function translate(b, btn) {
  const T = TXT[lang];
  if (!HTTP) { _alert(T.need); return; }
  if (!_confirm(T.ask)) return;
  try {
    const r = await fetch(`/api/${encodeURIComponent(b.dataset.course)}/job`, {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({kind: 'translate', key: '', target: b.dataset.target, ref: b.dataset.ref, lang})});
    let j = {}; try { j = await r.json(); } catch (e) {}
    if (!r.ok || !j.ok) throw new Error(j.error || `HTTP ${r.status}`);
  } catch (e) { _alert(T.fail + tr(e.message)); return; }
  watch(b, btn);
}
function trbars() {
  document.querySelectorAll('.trbar').forEach(b => {
    const have = (b.dataset.have || '').split(',').filter(Boolean), stale = (b.dataset.stale || '').split(',').filter(Boolean);
    const miss = !have.includes(lang), old = stale.includes(lang);
    b.hidden = !(miss || old);
    if (b.hidden) return;
    const T = TXT[lang];
    const part = ['flashcards', 'schedule'].includes(b.dataset.target);   // stale = còn mục chưa dịch
    b.innerHTML = `<span>${miss ? T.miss(pickLang(have)) : (part ? T.part : T.stale)}</span> <button type="button">${miss ? T.go : (part ? T.more : T.redo)}</button>`;
    const btn = b.querySelector('button');
    btn.onclick = () => translate(b, btn);
    if (HTTP) jobState(b).then(job => { if (job && job.state === 'running') watch(b, btn); }).catch(() => {});
  });
}
const _confirm = window.confirm.bind(window), _prompt = window.prompt.bind(window), _alert = window.alert.bind(window);
window.confirm = m => _confirm(trm(m));
window.prompt = (m, d) => _prompt(trm(m), d);
window.alert = m => _alert(trm(m));
const title0 = document.title;
function apply() {
  document.documentElement.lang = lang;
  walk(document.body);
  document.title = tr(title0);
  versions();
  trbars();
}
function setLang(L) {
  lang = window.CCD_LANG = L;
  try { localStorage.setItem(KEY, L); } catch (e) {}
  apply();
  window.dispatchEvent(new CustomEvent('ccd-lang', {detail: L}));
  if (HTTP) fetch('/api/ui', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({lang: L})}).catch(() => {});
}
const css = document.createElement('style');
css.textContent = '.langsel{margin-left:auto;font:inherit;font-size:13px;padding:1px 4px;border:1px solid var(--line);border-radius:6px;'
  + 'background:var(--bg);color:var(--fg)}.langsel.float{position:fixed;top:10px;right:14px;z-index:9}'
  + '.trbar{border:1px dashed var(--accent);border-radius:8px;padding:6px 12px;margin:10px 0;color:var(--muted);font-size:14px}'
  + '.trbar button{font:inherit;font-size:13px;margin-left:6px;padding:2px 10px;border-radius:6px;border:1px solid var(--accent);'
  + 'background:var(--soft);color:var(--accent);cursor:pointer}.trbar button:disabled{opacity:.7;cursor:default}';
document.head.appendChild(css);
const sel = document.createElement('select');
sel.setAttribute('data-noi18n', ''); sel.title = '🌐';
for (const l of ['ja', 'en', 'vi']) sel.add(new Option('🌐 ' + NAMES[l], l));
sel.value = lang;
sel.onchange = () => setLang(sel.value);
const nav = document.querySelector('nav.top');
if (nav) { sel.className = 'langsel'; nav.appendChild(sel); } else { sel.className = 'langsel float'; document.body.appendChild(sel); }
apply();
new MutationObserver(ms => { for (const m of ms) m.addedNodes.forEach(walk); }).observe(document.body, {childList: true, subtree: true});
document.documentElement.classList.remove('i18n-wait');
window.dispatchEvent(new CustomEvent('ccd-lang', {detail: lang}));
})();
"""


def proposed_box():
    """Trang khóa: có plan/schedule.proposed.csv (sau 🗓 Replan / đổi ngày thi) → khung xem, áp dụng hoặc bỏ đề xuất."""
    prop = read_csv('plan/schedule.proposed.csv')
    if not prop:
        return ''
    cur = {r['date']: r for r in read_csv('plan/schedule.csv')}
    new = {r['date']: r for r in prop}
    sig = lambda r: (r['type'], r['title'], r['minutes']) if r else None
    changed = [d for d in sorted(set(cur) | set(new)) if sig(cur.get(d)) != sig(new.get(d))]
    cell = lambda r: (f'{tx(r["title"])} <span class="muted">· {r["minutes"]}′</span>' if r else '<span class="muted">—</span>')
    rows = ''.join(f'<tr><td>{d[8:]}/{d[5:7]}</td><td>{cell(cur.get(d))}</td><td>{cell(new.get(d))}</td></tr>' for d in changed[:60])
    more = f'<p class="muted">… và {len(changed) - 60} ngày khác.</p>' if len(changed) > 60 else ''
    return (f'<section class="task"><b>🗓 Lịch đề xuất</b> — {len(prop)} buổi (lịch hiện tại {len(cur)} buổi), '
            f'{len(changed)} ngày thay đổi · <a href="../../plan/schedule.proposed.csv">xem CSV</a>'
            f'<div class="jobbar"><button class="job" data-kind="applyplan" data-key="course">✅ Áp dụng lịch mới</button>'
            f'<button type="button" class="job mini" id="discardplan">✗ Bỏ đề xuất</button></div>'
            + (f'<details><summary>Các ngày thay đổi</summary><table><thead><tr><th>Ngày</th><th>Trước</th><th>Sau</th></tr></thead>'
               f'<tbody>{rows}</tbody></table>{more}</details>' if changed else '')
            + '</section>')


def build_course():
    today = date.today().isoformat()
    plan = read_csv('plan/schedule.csv')
    logs = {r['date']: r for r in read_csv('progress/log.csv')}
    scores = read_csv('progress/scores.csv')
    stats = {r['topic']: r for r in read_csv('progress/topic-stats.csv')}

    moved = {}  # ngày gốc → các ngày học bù ("Bù MM-dd")
    for r in plan:
        m = re.match(r'Bù (\d{2})-(\d{2})', r['title'])
        if m:
            moved.setdefault(f'{r["date"][:4]}-{m.group(1)}-{m.group(2)}', []).append(r['date'])

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / 'topics').mkdir(parents=True)

    cards = parse_flashcards()
    groups = list(dict.fromkeys(c['group'] for c in cards))
    fc_lang = source_lang(COURSE.languages, 'flashcards', 'flashcards')
    fc_tr = flashcard_translations()
    for c in cards:
        c['l'] = fc_lang
        c['tr'] = {lang: m[c['id']] for lang, m in fc_tr.items() if c['id'] in m}
    fc_have = [fc_lang] + [lang for lang, m in fc_tr.items() if m and all(c['id'] in m for c in cards)]
    fc_part = [lang for lang, m in fc_tr.items() if m and lang not in fc_have]
    (OUT / 'flashcards.html').write_text(flashcards_page(cards, fc_have, fc_part), encoding='utf-8')
    sa = parse_self_assessment()
    if sa:
        (OUT / 'self-assessment.html').write_text(self_assessment_page(sa), encoding='utf-8')
    samples = parse_samples(COURSE)
    if samples:
        (OUT / 'samples.html').write_text(samples_page(samples), encoding='utf-8')
    sj = skilljar_body(COURSE_ID, NOTES)
    if sj:
        (OUT / 'skilljar.html').write_text(page(f'Tài liệu Skilljar {SHORT}', sj, 0), encoding='utf-8')

    # Bản đầy đủ theo chủ đề
    topic_pages = {}
    sources = [(p, p.stem, topic_title(p.stem)) for p in sorted(NOTES.glob('*.md'))
               if p.stem not in {s for _, s, _ in EXTRA_PAGES}]
    for src, name, title in sources + [e for e in EXTRA_PAGES if e[0].exists()]:
        target = 'flashcards' if name == 'flashcards' else 'note'
        (OUT / 'topics' / f'{name}.html').write_text(page(title, note_content(target, name, src), 1), encoding='utf-8')
        topic_pages[name] = title

    # Trang theo ngày học
    ticks = load_agenda(COURSE_DIR)
    score_days = exam_done_days(COURSE_DIR)
    day_exams = exams_by_day()
    day_links, study_days = {}, {}
    for r in plan:
        d = r['date']
        if d in moved:
            continue
        mat = primary_material(r)
        if not mat or mat[1] is None:
            continue
        s, text, label = mat
        entry = logs.get(d)
        done = bool(entry and entry['status'] == 'done')
        q = f' · {r["questions"]} câu, mục tiêu ≥ {r["target"]}%' if r['questions'] not in ('', '0') and r['target'] else ''
        status = (f'<span class="ok">✅ Đã check-in: {entry["status"]} · {entry["minutes"]} phút</span>' if entry
                  else '<span class="warn">Chưa check-in</span>' if d <= today else '')
        states, complete = agenda_status(COURSE_DIR, d, r['tasks'], ticks, score_days)
        ck = ('' if entry or d > today else
              f'<a class="ckbtn" href="../index.html#checkin={d}" data-ckfor="{d}"{"" if complete else " hidden"}>✅ Check-in</a>')
        task = (f'<section class="task"><h2>{r["dow"]} {d[8:]}/{d[5:7]}/{d[:4]} · {tx(r["title"])}</h2>'
                f'<div class="meta">Tuần {r["week"]} · {TYPE_LABEL.get(r["type"], r["type"])} · '
                f'{r["minutes"]} phút{q} · {status}</div>{task_list(r["tasks"], bool(entry), d, states)}'
                + ''.join(f'<div class="meta">Đọc thêm: {related_link(n, r, "../", groups)}</div>'
                          for n in related_notes(r, s))
                + (f'<div class="meta">Đề của buổi: {" · ".join(exam_links(day_exams[d], scores, "../"))}</div>' if d in day_exams else '')
                + f'<div class="jobbar"><button class="job ljob" data-kind="quiz" title="Nhờ Claude Code ra đề quiz theo bài này, làm trên web">📝 Tạo quiz</button>'
                  f'<button class="job ljob" data-kind="flashcard" title="Nhờ Claude Code bổ sung flashcard cho các ý của bài này chưa có thẻ">🃏 Tạo flashcard</button>'
                  f'{ck}</div>'
                + (f'<div class="muted">Tick đủ agenda thì hiện nút ✅ Check-in.</div>' if ck and not complete else '')
                + f'<div id="msg" class="muted"></div><div id="lout" class="task" style="white-space:pre-wrap" hidden data-noi18n></div>'
                + '</section>')

        content = note_content('note', s, NOTES / f'{s}.md', r)
        folder = OUT / d.replace('-', '')
        folder.mkdir(exist_ok=True)
        fname = f'{s}-phan-{label.split()[-1]}.html' if label else f'{s}.html'
        crumbs = f' <a href="../topics/{s}.html">Bản đầy đủ: {html.escape(r["topic"])}</a>'
        script = (f'<style>{JOBS_CSS}</style><script type="application/json" id="ls-data">'
                  f'{json.dumps({"course": COURSE_ID, "date": d, "page": page_url(f"{folder.name}/{fname}")})}</script>'
                  f'<script>{SAVER_JS}{AGENDA_JS}{LESSON_JS}</script>')
        (folder / fname).write_text(page(f'{d} · {r["title"]}', task + content + script,
                                         1, crumbs), encoding='utf-8')
        day_links[d] = (f'{folder.name}/{fname}', label)
        study_days.setdefault(s, []).append(d)

    n_exams = build_exams(scores, today)
    status = build_results(plan, logs, scores, today)
    (OUT / 'index.html').write_text(build_index(plan, logs, scores, stats, moved, day_links,
                                                study_days, topic_pages, today, cards, groups, course_status=status), encoding='utf-8')
    print(f'[{SHORT}] Đã xuất {len(day_links)} trang theo ngày, {len(topic_pages)} trang chủ đề, {n_exams} đề, '
          f'{len(cards)} flashcard → {OUT.relative_to(ROOT)}/index.html')


AGENDA_JS = r"""
// Agenda của buổi: tick từng mục → POST /api/<khóa>/agenda; xong hết thì hiện nút ✅ Check-in ([data-ckfor=<ngày>])
document.addEventListener('change', async e => {
  const cb = e.target.closest('input.ag'); if (!cb) return;
  const say = (t, cls) => { const m = document.getElementById('msg'); if (m) { m.textContent = t; m.className = cls || 'muted'; } };
  if (!Saver.HTTP) { cb.checked = !cb.checked; say('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án, trang sẽ tự chuyển sang.', 'warn'); return; }
  const day = cb.dataset.date, boxes = [...document.querySelectorAll(`input.ag[data-date="${day}"]`)];
  const done = [...new Set(boxes.filter(b => b.checked && !b.disabled).map(b => +b.dataset.i))];
  boxes.forEach(b => { if (+b.dataset.i === +cb.dataset.i) b.checked = cb.checked; });
  try {
    const j = await Saver.post('agenda', {date: day, done});
    document.querySelectorAll(`[data-ckfor="${day}"]`).forEach(x => { x.hidden = !j.complete; });
    document.querySelectorAll(`[data-agcount="${day}"]`).forEach(x => { x.textContent = `${j.done}/${j.total}`; });
    say(j.complete ? '✓ Agenda xong — bấm ✅ Check-in để ghi buổi học.' : `Agenda ${j.done}/${j.total}.`, j.complete ? 'ok' : 'muted');
  } catch (err) { cb.checked = !cb.checked; say('Không lưu được: ' + err.message, 'bad'); }
});
"""

LESSON_JS = r"""
// Trang bài học: 📝 Tạo quiz / 🃏 Tạo flashcard → job Claude Code chạy ngầm (POST /api/<khóa>/job)
const D = JSON.parse(document.getElementById('ls-data').textContent);
const say = (t, cls) => { const m = document.getElementById('msg'); m.textContent = t; m.className = cls || 'muted'; };
const LABEL = {quiz: 'tạo quiz cho bài này', flashcard: 'bổ sung flashcard cho bài này'};
let timer = null;
async function jobs() { return (await (await fetch(`/api/${encodeURIComponent(D.course)}/job`, {cache: 'no-store'})).json()).jobs || []; }
async function poll() {
  let list; try { list = await jobs(); } catch (e) { return; }
  let running = false;
  document.querySelectorAll('button.ljob').forEach(b => {
    const j = list.find(x => x.kind === b.dataset.kind && x.key === D.date);
    b.dataset.label = b.dataset.label || b.textContent;
    if (j && j.state === 'running') { running = true; b.disabled = true; b.textContent = `⏳ ${Math.max(0, Math.round((Date.now() / 1000 - j.started) / 60))}′`; }
    else { b.disabled = false; b.textContent = b.dataset.label; }
    if (j && j.state !== 'running' && sessionStorage.getItem('ccd-lesson-job') === `${j.kind}|${j.key}`) {
      sessionStorage.removeItem('ccd-lesson-job');
      const out = document.getElementById('lout'); out.hidden = false;
      out.innerHTML = (j.page ? `<a href="../${j.page}"><b>✍️ Làm bài</b></a>\n` : '') + String(j.output || j.error || '').replace(/[&<>]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;'}[c]));
      say(j.state === 'done' ? '✓ Claude Code đã xong.' : '✗ Chưa xong — xem log: ' + (j.log || ''), j.state === 'done' ? 'ok' : 'bad');
    }
  });
  if (running && !timer) timer = setInterval(poll, 6000);
  if (!running && timer) { clearInterval(timer); timer = null; }
}
document.addEventListener('click', async e => {
  const b = e.target.closest('button.ljob'); if (!b || b.disabled) return;
  if (!Saver.HTTP) { say('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án, trang sẽ tự chuyển sang.', 'warn'); return; }
  if (!confirm(`Nhờ Claude Code ${LABEL[b.dataset.kind]}?\nChạy ngầm vài phút, dùng hạn mức Claude Code của bạn.`)) return;
  try {
    await Saver.post('job', {kind: b.dataset.kind, key: D.date, from: 'lesson'});
    sessionStorage.setItem('ccd-lesson-job', `${b.dataset.kind}|${D.date}`);
    say(`Đã gửi cho Claude Code — có thể đọc bài tiếp, xong sẽ hiện ở đây.`); poll();
  } catch (err) { say('Không gửi được: ' + err.message, 'bad'); }
});
Saver.start(null, say, 'tick agenda, 📝 🃏 gửi lệnh cho Claude Code chạy ngầm').then(ok => { if (ok) poll(); });
"""

JOBS_CSS = """
button.job{font:inherit;font-size:13px;padding:2px 10px;border-radius:6px;border:1px solid var(--accent);
background:var(--soft);color:var(--accent);cursor:pointer;margin:2px 4px 0 0}
button.job.mini{padding:1px 6px;border-color:var(--line);color:var(--muted)}
button.job:disabled{cursor:default;opacity:.8;color:var(--muted);border-color:var(--line)}
.jobbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0}
#out{white-space:pre-wrap}#out h2{white-space:normal}
dialog{border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--fg);padding:16px 20px;min-width:300px}
dialog label{display:block;margin:8px 0}dialog select,dialog input,dialog textarea{font:inherit;width:100%;padding:4px 8px;
border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg)}
dialog .row{display:flex;gap:8px;justify-content:flex-end;margin-top:12px}
dialog button{font:inherit;padding:5px 14px;border-radius:6px;border:1px solid var(--line);background:var(--soft);color:var(--fg);cursor:pointer}
"""

JOBS_JS = r"""
const D = JSON.parse(document.getElementById('ix-data').textContent);
const $ = id => document.getElementById(id);
const setMsg = (t, cls) => { $('msg').textContent = t; $('msg').className = cls || 'muted'; };
const esc = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const md = t => esc(t).replace(/^#{1,4} (.*)$/gm, '<b>$1</b>').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`\n]+)`/g, '<code>$1</code>');
const NAME = {hoc: 'Soạn bài', quiz: 'Ra đề quiz', mock: 'Ra đề mock', checkin: 'Check-in', lich: 'Lịch', tiendo: 'Tiến độ', applyplan: 'Áp dụng lịch mới'};
const ASK = {hoc: 'soạn bài cho buổi', quiz: 'ra đề quiz cho buổi', mock: 'ra đề mock cho buổi', tiendo: 'chạy báo cáo tiến độ'};
const today = () => new Date().toLocaleDateString('sv-SE');
let polling = null, watching = new Set();
const tag = j => `${j.kind}|${j.key}`;

async function jobs() {
  const r = await fetch(`/api/${encodeURIComponent(D.course)}/job`, {cache: 'no-store'});
  return (await r.json()).jobs || [];
}
function showOut(j) {
  $('out').hidden = false;
  $('outt').textContent = `/${j.kind} ${j.key} · ${j.state === 'done' ? '✓ xong' : '✗ chưa xong'} · ${new Date(j.finished * 1000).toLocaleTimeString()}`;
  $('outb').innerHTML = md(j.output || '') + (j.error ? `\n<span class="bad">${esc(j.error)} — log: ${esc(j.log)}</span>` : '');
}
function paint(list) {
  document.querySelectorAll('button.job').forEach(b => {
    const key = b.dataset.key === 'today' ? today() : b.dataset.key;
    const j = list.find(x => x.kind === b.dataset.kind && x.key === key);
    b.dataset.label = b.dataset.label || b.textContent;
    if (j && j.state === 'running') { b.disabled = true; b.textContent = `⏳ ${Math.max(0, Math.round((Date.now() / 1000 - j.started) / 60))}′`; }
    else if (j && j.state === 'done' && j.page) { b.outerHTML = `<a href="${j.page}"><b>${j.kind === 'hoc' ? '📖 Bài học mới' : '✍️ Làm bài'}</b></a>`; }
    else { b.disabled = false; b.textContent = b.dataset.label; }
  });
}
async function poll() {
  let list; try { list = await jobs(); } catch (e) { return; }
  const running = list.find(j => j.state === 'running');
  const finishedNow = list.filter(j => j.state !== 'running' && watching.has(tag(j)));
  if (finishedNow.length) { sessionStorage.setItem('ccd-last-job', tag(finishedNow[0])); location.reload(); return; }
  paint(list);
  list.filter(j => j.state === 'running').forEach(j => watching.add(tag(j)));
  if (running) setMsg(`⏳ Claude Code đang chạy /${running.kind} ${running.key}… Có thể đóng trang, quay lại sau.`);
  const last = list.filter(j => j.finished).sort((x, y) => y.finished - x.finished)[0];
  if (last && (sessionStorage.getItem('ccd-last-job') === tag(last) || Date.now() / 1000 - last.finished < 900)) showOut(last);
  if (running && !polling) polling = setInterval(poll, 6000);
  if (!running && polling) { clearInterval(polling); polling = null; }
}
async function run(kind, key, extra) {
  try { await Saver.post('job', {kind, key, ...extra}); setMsg(`Đã gửi /${kind} ${key} cho Claude Code.`); poll(); }
  catch (err) { setMsg('Không gửi được: ' + err.message, 'bad'); }
}
document.addEventListener('click', e => {
  const b = e.target.closest('button.job'); if (!b || b.disabled) return;
  if (!Saver.HTTP) { setMsg('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án, trang sẽ tự chuyển sang.', 'warn'); return; }
  const kind = b.dataset.kind, key = b.dataset.key === 'today' ? today() : b.dataset.key;
  if (kind === 'checkin') {
    $('ckdate').textContent = key; $('ck').dataset.key = key; $('ckmin').value = b.dataset.min || 45; $('ck').showModal(); return;
  }
  if (kind === 'tiendo' && key === 'replan') {
    const note = prompt('Nhờ Claude Code lập lịch bù (replan) cho khóa này?\nLịch đề xuất ghi vào schedule.proposed.csv — lịch hiện tại '
      + 'chưa đổi cho tới khi bạn bấm “Áp dụng lịch mới”. Chạy ngầm vài phút, dùng hạn mức Claude Code.\n\n'
      + 'Yêu cầu thêm (tùy chọn, vd “dồn bài sang cuối tuần”):', '');
    if (note !== null) run(kind, key, {note});
    return;
  }
  if (kind === 'applyplan') {
    if (confirm('Áp dụng lịch đề xuất?\nBấm OK nghĩa là bạn xác nhận thay schedule.csv (bản cũ được sao lưu). Dùng hạn mức Claude Code.')) run(kind, key, {});
    return;
  }
  if (ASK[kind] && !confirm(`Nhờ Claude Code ${ASK[kind]} ${kind === 'tiendo' ? '(' + key + ')' : key}?\nChạy ngầm vài phút, dùng hạn mức Claude Code của bạn.`)) return;
  run(kind, key, {});
});
if ($('discardplan')) $('discardplan').onclick = async () => {
  if (!Saver.HTTP) { setMsg('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.', 'warn'); return; }
  if (!confirm('Bỏ lịch đề xuất? Lịch hiện tại giữ nguyên.')) return;
  try { await Saver.post('discard', {}); setMsg('Đã bỏ lịch đề xuất.', 'ok'); setTimeout(() => location.reload(), 700); }
  catch (err) { setMsg('Không bỏ được: ' + err.message, 'bad'); }
};
$('ckstatus').onchange = () => { const s = $('ckstatus').value === 'skipped'; $('ckmin').disabled = $('ckconf').disabled = s; };
$('ckcancel').onclick = () => $('ck').close();
$('ckform').onsubmit = e => {
  e.preventDefault(); $('ck').close();
  run('checkin', $('ck').dataset.key, {status: $('ckstatus').value, minutes: +$('ckmin').value, confidence: +$('ckconf').value, notes: $('cknote').value});
};
// Tới từ nút ✅ Check-in ở cổng / trang kết quả: index.html#checkin=<ngày> → mở form check-in của buổi đó
function openCheckinFromHash() {
  const m = location.hash.match(/checkin=(\d{4}-\d{2}-\d{2})/); if (!m) return;
  history.replaceState(null, '', location.pathname);
  const b = document.querySelector(`button.job[data-kind="checkin"][data-key="${m[1]}"]`);
  if (b && b.hidden) { b.closest('tr').scrollIntoView({block: 'center'}); setMsg(`Buổi ${m[1]}: hoàn thành agenda trước rồi mới check-in.`, 'warn'); }
  else if (b) { b.scrollIntoView({block: 'center'}); b.click(); }
  else setMsg(`Buổi ${m[1]} đã check-in hoặc không cần check-in.`);
}
Saver.start(null, setMsg, 'các nút ✨ 📝 ✅ 📋 gửi lệnh cho Claude Code chạy ngầm').then(ok => { if (ok) poll(); openCheckinFromHash(); });
"""


def build_index(plan, logs, scores, stats, moved, day_links, study_days, topic_pages, today, cards, groups, course_status=None):
    ticks, score_days = load_agenda(COURSE_DIR), exam_done_days(COURSE_DIR)
    day_exams = exams_by_day()
    exam = next((r['date'] for r in plan if r['type'] == 'exam'), '')
    left = (date.fromisoformat(exam) - date.fromisoformat(today)).days if exam else ''
    score_by_date = {}
    for s in scores:
        score_by_date.setdefault(s['date'], []).append(s)

    def result_link(s):
        found = sorted(COURSE_DIR.glob(f'exams/*/{s["id"]}.result.docx'))
        label = f'{html.escape(s["id"])} <b>{s["score_pct"]}%</b>'
        return f'<a href="../../{found[0].relative_to(COURSE_DIR).as_posix()}">{label}</a>' if found else label

    rows_html, week = [], None
    exams_now = set(exam_files())
    for r in plan:
        d = r['date']
        if r['week'] != week:
            week = r['week']
            rows_html.append(f'<tr><th colspan="6">Tuần {week}</th></tr>')
        entry = logs.get(d)
        if d in moved:
            status = 'dời sang ' + ', '.join(f'{x[8:]}/{x[5:7]}' for x in moved[d])
            if entry:
                status = f'<span class="ok">✅ {entry["status"]}</span> · ' + status
            cls = 'moved'
        elif entry:
            mark = {'done': ('ok', '✅ done'), 'partial': ('warn', '◐ partial'), 'skipped': ('bad', '✗ skipped')}
            c, t = mark.get(entry['status'], ('muted', entry['status']))
            status, cls = f'<span class="{c}">{t} · {entry["minutes"]}′</span>', ''
        elif d < today and r['type'] != 'exam':
            status, cls = '<span class="bad">⚠ nợ</span>', ''
        else:
            status, cls = ('<b>hôm nay</b>' if d == today else ''), ''
        if d == today:
            cls += ' today'
        docs = []
        if d in day_links:
            href, label = day_links[d]
            docs.append(f'<a href="{href}">📖 Bài học{" " + label if label else ""}</a>')
        elif d not in moved:
            mat = primary_material(r)
            if mat and mat[1] is None:
                docs.append(f'<span class="{"bad" if d <= today else "muted"}">chưa soạn{" " + mat[2] if mat[2] else ""}</span> '
                            f'<button class="job" data-kind="hoc" data-key="{d}" title="Nhờ Claude Code soạn bài cho buổi này">✨ Soạn bài</button>')
        for n in related_notes(r, (primary_material(r) or ('',))[0]):
            docs.append(related_link(n, r, '', groups))
        acts = []
        mine = day_exams.get(d, [])
        if mine:
            docs.append(' · '.join(exam_links(mine, scores)))
        for kind in ('quiz', 'mock'):
            m = re.search(rf'/{kind}\s+(?:\S+\s+)?([1-6])\b', r['tasks']) if kind == 'mock' else None
            if any(eid.startswith('mock') == (kind == 'mock') for eid, _ in mine):
                continue   # buổi đã có đề loại này (link ở trên)
            if m and f'mock-{m.group(1)}' in exams_now:
                acts.append(f'<a href="exams/mock-{m.group(1)}.html">✍️ mock-{m.group(1)}</a>')
            elif re.search(rf'/{kind}\s', r['tasks']):
                acts.append(f'<button class="job" data-kind="{kind}" data-key="{d}" title="Nhờ Claude Code ra đề, làm trên web">📝 Ra đề</button>')
        if d <= today and r['type'] != 'rest' and not entry:
            states, complete = agenda_status(COURSE_DIR, d, r['tasks'], ticks, score_days)
            if states:
                docs.append(f'<details class="ag"{" open" if d == today and not complete else ""}><summary>Agenda '
                            f'<span data-agcount="{d}">{sum(map(bool, states))}/{len(states)}</span></summary>'
                            f'{task_list(r["tasks"], False, d, states)}</details>')
            acts.append(f'<button class="job" data-kind="checkin" data-key="{d}" data-min="{r["minutes"]}" data-ckfor="{d}"'
                        f'{"" if complete else " hidden"}>✅ Check-in</button>')
        acts.append(f'<button class="job mini" data-kind="lich" data-key="{d}" title="Lịch chi tiết ngày này (/lich)">📋</button>')
        docs.append(''.join(acts))
        sc = ' · '.join(result_link(s) for s in score_by_date.get(d, []))
        topic = '' if r['topic'] == 'Tổng hợp' else f'<div class="muted" data-noi18n>{html.escape(r["topic"])}</div>'
        rows_html.append(
            f'<tr class="{cls.strip()}"><td style="white-space:nowrap">{r["dow"]} {d[8:]}/{d[5:7]}</td>'
            f'<td><span class="badge">{TYPE_LABEL.get(r["type"], r["type"])}</span></td>'
            f'<td>{tx(r["title"])}{topic}</td><td>{r["minutes"]}′</td>'
            f'<td>{status}{"<br>" + sc if sc else ""}</td><td>{"<br>".join(docs)}</td></tr>')

    topic_cards = []
    for topic, section in TOPICS:
        s = slug(topic)
        st = stats.get(topic)
        acc = f'{st["accuracy_pct"]}% ({st["correct"]}/{st["attempted"]})' if st and st['attempted'] not in ('', '0') else '—'
        days = ', '.join(f'<a href="{day_links[d][0]}">{d[8:]}/{d[5:7]}</a>' for d in study_days.get(s, []))
        name = (f'<a href="topics/{s}.html"><b>{html.escape(topic)}</b></a>' if s in topic_pages
                else f'<b>{html.escape(topic)}</b> <span class="muted">· chưa soạn</span>')
        topic_cards.append(f'<div class="card">{name} <span class="badge">{section}</span>'
                     f'<div class="muted">Đúng: {acc}</div>{"<div>Ngày học: " + days + "</div>" if days else ""}</div>')
    extras = ''.join(f'<li><a href="topics/{s}.html">{html.escape(t)}</a></li>'
                     for _, s, t in EXTRA_PAGES if s in topic_pages)
    count = {g: sum(c['group'] == g for c in cards) for g in groups}
    flash = ' · '.join(f'<a href="flashcards.html#g={quote(g)}">{html.escape(g)}</a> ({count[g]})' for g in groups)

    body = (f'<h1>Tài liệu học {SHORT}</h1>'
            f'<p class="muted">Cập nhật {today} · ngày thi {exam} (còn {left} ngày)'
            f'<button type="button" id="refresh" data-course="{COURSE_ID}" title="Xuất lại HTML của khóa từ dữ liệu mới nhất">🔄 Cập nhật trang</button></p>'
            + (status_banner(course_status) if course_status else '') +
            f'<div class="jobbar"><button class="job" data-kind="lich" data-key="today">📅 Lịch hôm nay</button>'
            f'<button class="job" data-kind="tiendo" data-key="tuan">📊 Tiến độ tuần</button>'
            f'<button class="job" data-kind="tiendo" data-key="full">📈 Tiến độ toàn bộ</button>'
            f'<button class="job" data-kind="tiendo" data-key="replan" title="Nhờ Claude Code lập lịch bù (chưa áp dụng cho tới khi bạn bấm Áp dụng)">🗓 Replan</button></div>'
            + proposed_box() +
            f'<div id="msg" class="muted"></div>'
            f'<section id="out" class="task" hidden><h2 id="outt"></h2><div id="outb" data-noi18n></div></section>'
            f'<dialog id="ck"><form id="ckform"><b>✅ Check-in buổi <span id="ckdate"></span></b>'
            f'<label>Trạng thái <select id="ckstatus"><option value="done">Hoàn thành</option>'
            f'<option value="partial">Một phần</option><option value="skipped">Bỏ buổi</option></select></label>'
            f'<label>Số phút <input id="ckmin" type="number" min="1" max="600" value="45"></label>'
            f'<label>Mức hiểu <select id="ckconf"><option value="4">4 · Tự tin</option><option value="3" selected>3 · Tạm ổn</option>'
            f'<option value="2">2 · Còn mơ hồ</option><option value="1">1 · Chưa hiểu</option></select></label>'
            f'<label>Ghi chú <textarea id="cknote" rows="2"></textarea></label>'
            f'<div class="row"><button type="button" id="ckcancel">Hủy</button><button type="submit">Gửi</button></div></form></dialog>'
            f'<div class="task"><b><a href="flashcards.html">🃏 Ôn flashcards</a></b> — {len(cards)} thẻ: {flash}</div>'
            f'<h2>Theo ngày học</h2><table><thead><tr><th>Ngày</th><th>Loại</th><th>Nội dung</th>'
            f'<th>Phút</th><th>Trạng thái · điểm</th><th>Tài liệu</th></tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody></table>'
            f'<h2 id="topics">Theo chủ đề</h2><div class="cards">{"".join(topic_cards)}</div>'
            f'<h2>Khác</h2><ul>{extras}</ul>')
    body = body.replace('<h2>Theo ngày học</h2>', '<h2>Theo ngày học</h2>' + schedule_trbar(), 1)
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Tài liệu học {SHORT}</title><style>{CSS}{RESULT_CSS}{JOBS_CSS}</style></head><body>{nav_html(0)}<main>{body}</main>'
            f'<script type="application/json" id="ix-data">'
            f'{json.dumps({"course": COURSE_ID, "page": page_url("index.html")})}</script>'
            f'<script>{SAVER_JS}{JOBS_JS}{REFRESH_JS}{AGENDA_JS}</script></body></html>')


# ---------- đề thi của khóa ----------

EXAM_CSS = """
.ex .bar{position:sticky;top:41px;z-index:4;background:var(--bg);border-bottom:1px solid var(--line);
display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:8px 0;margin-bottom:8px}
.ex button{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid var(--line);background:var(--soft);color:var(--fg);cursor:pointer}
.ex button:hover{border-color:var(--accent)}.ex button.primary{background:var(--accent);color:#fff;border-color:var(--accent)}
.ex .timer{font-variant-numeric:tabular-nums}.ex .over{color:var(--bad);font-weight:600}
.ex .nav{display:flex;flex-wrap:wrap;gap:4px;margin:8px 0}
.ex .nav a{display:inline-block;min-width:34px;text-align:center;padding:2px 6px;border:1px solid var(--line);border-radius:6px;font-size:13px;color:var(--fg)}
.ex .nav a.ans{background:color-mix(in srgb,var(--accent) 18%,transparent);border-color:var(--accent)}
.ex .nav a.gs{border-style:dashed;border-color:var(--warn)}
.ex .q{border:1px solid var(--line);border-radius:10px;padding:12px 18px;margin:18px 0;scroll-margin-top:110px}
.ex .q h3{margin:.2em 0 .4em}
.ex .opt{display:flex;gap:10px;align-items:flex-start;border:1px solid var(--line);border-radius:8px;padding:6px 12px;margin:8px 0;cursor:pointer}
.ex .opt:hover{border-color:var(--accent)}.ex .opt input{margin-top:7px}.ex .opt b{min-width:1.3em;margin-top:2px}
.ex .opt .t>:first-child{margin-top:0}.ex .opt .t>:last-child{margin-bottom:0}.ex .opt .t{flex:1;min-width:0}
.ex .opt.pick{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 8%,transparent)}
.ex .sum{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:6px;background:var(--soft);padding:10px 16px;margin:14px 0}
.ex fieldset{border:0;padding:0;margin:0}.ex fieldset:disabled .opt{cursor:default;opacity:.85}
"""

EXAM_JS = r"""
const D = JSON.parse(document.getElementById('ex-data').textContent);
const KEY = `${D.course}-exam-${D.id}`;
const $ = id => document.getElementById(id);
const fresh = () => ({ans: {}, guess: {}, start: null, retake: false});
let st = fresh();
try { st = Object.assign(fresh(), JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
const persist = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {} };
const setMsg = (t, cls) => { $('msg').textContent = t; $('msg').className = cls || 'muted'; };
const mmss = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
let locked = D.graded && !st.retake, sending = false;

function paint() {
  document.querySelectorAll('.q').forEach(q => {
    const n = q.dataset.n, pick = st.ans[n] || [];
    q.querySelectorAll('input.o').forEach(i => { i.checked = pick.includes(i.value); i.closest('.opt').classList.toggle('pick', i.checked); });
    q.querySelector('input.g').checked = !!st.guess[n];
  });
  $('nav').innerHTML = D.qs.map(n => `<a href="#q${n}" class="${(st.ans[n] || []).length ? 'ans' : ''} ${st.guess[n] ? 'gs' : ''}">${n}</a>`).join('');
  const done = D.qs.filter(n => (st.ans[n] || []).length).length;
  $('count').textContent = `Đã trả lời ${done}/${D.qs.length}`;
  document.querySelectorAll('fieldset').forEach(f => { f.disabled = locked; });
  $('submit').hidden = locked; $('submit2').hidden = locked;
  $('retake').hidden = !locked;
  $('graded').hidden = !D.graded || st.retake;
}
function tick() {
  if (locked || !st.start) { $('timer').textContent = ''; return; }
  const s = Math.round((Date.now() - st.start) / 1000), lim = (D.minutes || 0) * 60;
  $('timer').textContent = `⏱ ${mmss(s)}` + (lim ? ` / ${D.minutes}:00` : '');
  $('timer').className = 'timer' + (lim && s > lim ? ' over' : '');
}
document.addEventListener('change', e => {
  const q = e.target.closest('.q'); if (!q || locked) return;
  const n = q.dataset.n;
  if (!st.start) st.start = Date.now();
  if (e.target.classList.contains('g')) st.guess[n] = e.target.checked;
  else {
    let pick = [...q.querySelectorAll('input.o:checked')].map(i => i.value);
    const k = +q.dataset.multi;
    if (k > 1 && pick.length > k) { e.target.checked = false; pick = pick.filter(x => x !== e.target.value);
      setMsg(`Câu ${n} chỉ chọn ${k} đáp án.`, 'warn'); }
    st.ans[n] = pick;
  }
  persist(); paint();
});
async function submit() {
  if (sending) return;
  if (!Saver.HTTP) { setMsg('Chưa bật chế độ lưu nên chưa nộp được — mở một phiên Claude Code trong dự án, trang sẽ tự chuyển sang.', 'bad'); return; }
  const miss = D.qs.filter(n => !(st.ans[n] || []).length);
  const short = D.multi.filter(([n, k]) => (st.ans[n] || []).length && (st.ans[n] || []).length !== k).map(([n]) => n);
  let warn = miss.length ? `Còn ${miss.length} câu chưa chọn (${miss.join(', ')}) — tính là sai.\n` : '';
  if (short.length) warn += `Câu chọn nhiều chưa đủ số đáp án: ${short.join(', ')}.\n`;
  if (!confirm(warn + 'Nộp bài?')) return;
  sending = true; $('submit').disabled = $('submit2').disabled = true; setMsg('Đang chấm…');
  try {
    const seconds = st.start ? Math.round((Date.now() - st.start) / 1000) : 0;
    const j = await Saver.post('exam', {id: D.id, answers: st.ans, guess: st.guess, seconds, retake: !!st.retake});
    localStorage.removeItem(KEY);
    const tgt = j.target != null ? ` · target ≥ ${j.target}% → ${j.passed ? 'ĐẠT' : 'CHƯA ĐẠT'}` : '';
    $('result').hidden = false;
    $('result').innerHTML = `<b>${j.score_pct}% (${j.correct}/${j.total})</b>${tgt}` +
      (j.estimate != null ? ` · dự báo ${j.estimate}% → ${j.level}` : '') +
      ` · đã lưu <code>${j.result_file}</code>, điểm và thống kê chủ đề.<br><a href="${j.result_page}">👉 Xem kết quả và giải thích chi tiết</a>`;
    setMsg('✓ Đã nộp và lưu kết quả. Quay lại Claude Code gõ “đã nộp” để xem phân tích.', 'ok');
    D.graded = true; st = fresh(); locked = true; paint(); window.scrollTo({top: 0, behavior: 'smooth'});
  } catch (e) {
    setMsg(`Chưa nộp được (${e.message}) — bài làm vẫn giữ trong trình duyệt, bấm Nộp bài để thử lại.`, 'bad');
  } finally { sending = false; $('submit').disabled = $('submit2').disabled = false; }
}
$('submit').onclick = submit; $('submit2').onclick = submit;
$('retake').onclick = () => {
  if (!confirm('Làm lại đề này (retake)? Kết quả lưu thành result-N, không cộng vào thống kê chủ đề.')) return;
  st = fresh(); st.retake = true; locked = false; persist(); paint(); window.scrollTo({top: 0});
};
const carried = Saver.takeCarry();
if (carried) { st = Object.assign(fresh(), carried); locked = D.graded && !st.retake; persist(); }
paint(); tick(); setInterval(tick, 1000);
Saver.start(() => (Object.keys(st.ans).length ? st : null), setMsg, 'bấm Nộp bài là chấm và lưu kết quả ngay');
"""


def exam_take_page(eid, text, results, src=None):
    """Trang làm bài: dựng từ <id>.md (không có đáp án) + bản dịch exams/<ngày>/i18n/<id>.<lang>.md (cùng số câu, chữ cái).
    results: [Path] các result đã có."""
    qs = parse_exam(text)
    meta = exam_meta(text)
    vers = versions('exam', eid, src)[0] if src else {source_lang(COURSE.languages, 'exam', eid): text}
    parsed = {lang: {q['n']: q for q in parse_exam(t)} for lang, t in vers.items()}
    have = [lang for lang, m in parsed.items() if all(q['n'] in m for q in qs)]
    cards = []
    for q in qs:
        multi = q['multi']
        bodies = {lang: render(m[q['n']]['body'], 1)[0] for lang, m in parsed.items() if q['n'] in m}
        optx = {lang: dict(m[q['n']]['options']) for lang, m in parsed.items() if q['n'] in m}
        opts = ''.join(
            f'<label class="opt"><input class="o" type="{"checkbox" if multi > 1 else "radio"}" name="q{q["n"]}" value="{L}">'
            f'<b>{L}.</b><div class="t">{lv_block({lang: render(o[L], 1)[0] for lang, o in optx.items() if L in o})}</div></label>'
            for L, t in q['options'])
        cards.append(f'<section class="q" id="q{q["n"]}" data-n="{q["n"]}" data-multi="{multi}"><h3>Câu {q["n"]}</h3>'
                     f'{lv_block(bodies)}<fieldset>{opts}'
                     f'<label class="muted"><input class="g" type="checkbox"> Đoán (?)</label></fieldset></section>')
    last = sorted(results)[-1] if results else None
    data = json.dumps({'course': COURSE_ID, 'id': eid, 'page': page_url(f'exams/{eid}.html'), 'minutes': meta['minutes'],
                       'qs': [q['n'] for q in qs], 'multi': [[q['n'], q['multi']] for q in qs if q['multi'] > 1],
                       'graded': bool(results)}, ensure_ascii=False).replace('</', '<\\/')
    graded = (f'<div id="graded" class="sum" hidden>Đề đã chấm · <a href="{last.name[:-3]}.html">✅ xem kết quả</a>'
              f'{" (" + str(len(results)) + " lần làm)" if len(results) > 1 else ""}.</div>' if last else '<div id="graded" hidden></div>')
    body = (f'<div class="ex"><h1>{html.escape(meta["title"] or eid)}</h1>'
            f'<p class="muted">Chọn đáp án, đánh dấu <b>Đoán</b> câu phân vân. Đồng hồ chạy từ lần chọn đầu tiên; bài làm tự giữ trong trình duyệt. '
            f'Bấm <b>Nộp bài</b> → chấm và lưu kết quả ngay. Không tra cứu khi làm.</p>'
            f'<div class="bar"><span id="timer" class="timer"></span><span id="count" class="muted"></span>'
            f'<button id="submit" class="primary">📨 Nộp bài</button><button id="retake" hidden>🔁 Làm lại (retake)</button>'
            f'<span id="msg" class="muted"></span></div>'
            f'{trbar("exam", eid, have) if src else ""}'
            f'{graded}<div id="result" class="sum" hidden></div><div id="nav" class="nav"></div>'
            + ''.join(cards) +
            f'<p><button id="submit2" class="primary">📨 Nộp bài</button></p></div>'
            f'<script type="application/json" id="ex-data">{data}</script><script>{SAVER_JS}{EXAM_JS}</script>')
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{SHORT} · {eid}</title><style>{CSS}{EXAM_CSS}</style></head><body>'
            + nav_html(1) + f'<main>{body}</main></body></html>')


def exams_by_day():
    """{ngày buổi học: [(id, info exam_files)]} — theo progress/exam-days.json, không có thì ngày thư mục đề."""
    mapping, out = load_exam_days(COURSE_DIR), {}
    for eid, e in sorted(exam_files().items()):
        if e['q']:
            out.setdefault(exam_day(eid, e['folder'], mapping), []).append((eid, e))
    return out


def exam_links(items, scores, prefix=''):
    """Link đề của một buổi: ✍️ chưa làm / ✅ điểm gần nhất."""
    last = {s['id']: s for s in scores}
    out = []
    for eid, e in items:
        s = last.get(eid)
        out.append(f'<a href="{prefix}exams/{eid}.html">✅ {html.escape(eid)} <b>{s["score_pct"]}%</b></a>' if s
                   else f'<a href="{prefix}exams/{eid}.html">✍️ Làm bài: {html.escape(eid)}</a>')
    return out


def exam_files():
    """{id: {'q': Path | None, 'results': [Path], 'folder': yyyymmdd}} — bỏ qua mọi *.key.md."""
    exams = {}
    for md in sorted((COURSE_DIR / 'exams').glob('*/*.md')):
        name = md.name
        if name.endswith('.key.md'):
            continue
        m = re.match(r'(.+?)\.result(-\d+)?\.md$', name)
        eid = m.group(1) if m else name[:-3]
        e = exams.setdefault(eid, {'q': None, 'results': [], 'folder': md.parent.name})
        if m:
            e['results'].append(md)
        else:
            e['q'] = md
            e['folder'] = md.parent.name
    return exams


def build_exams(scores, today):
    exams = exam_files()
    (OUT / 'exams').mkdir(exist_ok=True)
    by_id = {}
    for sc in scores:
        by_id.setdefault(sc['id'], []).append(sc)
    rows = []
    for eid, e in sorted(exams.items(), key=lambda kv: (kv[1]['folder'], kv[0]), reverse=True):
        links = []
        if e['q']:
            text = e['q'].read_text(encoding='utf-8-sig')
            title = text.splitlines()[0].lstrip('# ').strip() if text.strip() else eid
            if parse_exam(text):
                (OUT / 'exams' / f'{eid}.html').write_text(exam_take_page(eid, text, e['results'], e['q']), encoding='utf-8')
                links.append(f'<a href="exams/{eid}.html">{"📄 Đề" if e["results"] else "✍️ Làm bài"}</a>')
            else:
                body, toc = render(text, 1)
                (OUT / 'exams' / f'{eid}.html').write_text(page(f'{SHORT} · {eid}', body, 1), encoding='utf-8')
                links.append(f'<a href="exams/{eid}.html">📄 Đề</a>')
            docx = e['q'].with_suffix('.docx')
            if docx.exists():
                links.append(f'<a href="../../{docx.relative_to(COURSE_DIR).as_posix()}">docx</a>')
        else:
            title = eid
        for r in sorted(e['results']):
            rname = r.name[:-3]
            body, toc = render(r.read_text(encoding='utf-8-sig'), 1)
            (OUT / 'exams' / f'{rname}.html').write_text(page(f'{SHORT} · {rname}', toc_html(toc) + f'<div data-noi18n>{body}</div>', 1),
                                                       encoding='utf-8')
            links.append(f'<a href="exams/{rname}.html">✅ {html.escape(rname.split(".", 1)[1])}</a>')
        sc = by_id.get(eid, [])
        score = ' · '.join(f'<b>{x["score_pct"]}%</b> ({x["correct"]}/{x["total"]}, {x["date"][5:]})' for x in sc)
        weak = '; '.join(x['weak_topics'] for x in sc if x.get('weak_topics'))
        d = e['folder']
        rows.append(f'<tr><td style="white-space:nowrap">{d[6:8]}/{d[4:6]}/{d[:4]}</td>'
                    f'<td><b>{html.escape(eid)}</b><div class="muted">{html.escape(title)}</div></td>'
                    f'<td>{score or "<span class=muted>chưa chấm</span>"}</td>'
                    f'<td class="muted">{html.escape(weak)}</td><td>{" · ".join(links)}</td></tr>')
    trend = ' → '.join(f'{x["id"]} {x["score_pct"]}%' for x in scores if x['type'] in ('mock', 'full'))
    body = (f'<h1>📝 Đề thi {SHORT}</h1>'
            f'<p class="muted">{len(exams)} đề · đáp án (<code>*.key.md</code>) không bao giờ được xuất ra đây. '
            f'Ra đề mới: <code>/quiz {COURSE_ID}</code>, <code>/mock {COURSE_ID} N</code>.</p>'
            + (f'<div class="task"><b>Xu hướng mock:</b> {html.escape(trend)}</div>' if trend else '')
            + '<table><thead><tr><th>Ngày ra đề</th><th>Đề</th><th>Điểm</th><th>Chủ đề yếu</th><th>Xem</th></tr></thead>'
            f'<tbody>{"".join(rows) or "<tr><td colspan=5 class=muted>Chưa có đề nào.</td></tr>"}</tbody></table>')
    (OUT / 'exams.html').write_text(page(f'Đề thi {SHORT}', body, 0), encoding='utf-8')
    return len(exams)


# ---------- 📊 kết quả & trạng thái ----------

RESULT_CSS = """
.viz{--s1:#257de0;--grid:#e7e7e7;--base:#c2c2c2;position:relative}
@media (prefers-color-scheme:dark){.viz{--s1:#338ced;--grid:#303030;--base:#474747}}
.viz svg{width:100%;height:auto;display:block;overflow:visible}
.viz .grid{stroke:var(--grid);stroke-width:1}.viz .base{stroke:var(--base);stroke-width:1}
.viz .axis{fill:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}
.viz .lbl{fill:var(--fg);font-size:13px}.viz .val{fill:var(--fg);font-size:12px;font-weight:600}
.viz .val,.viz .axis{paint-order:stroke;stroke:var(--bg);stroke-width:4px;stroke-linejoin:round}
td.small{font-size:13px;color:var(--muted)}
.viz .line{fill:none;stroke:var(--s1);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.viz .pt{fill:var(--s1);stroke:var(--bg);stroke-width:2}.viz .pt:focus,.viz [data-tip]:focus{outline:none}
.viz .pt.on{r:6}.viz .bar{fill:var(--s1)}.viz g[data-tip]:hover .bar,.viz g[data-tip]:focus .bar{opacity:.8}
.viz .ref{stroke:var(--fg);stroke-width:1;opacity:.55}.viz .xh{stroke:var(--base);stroke-width:1}
.tip{position:absolute;pointer-events:none;background:var(--bg);border:1px solid var(--line);border-radius:6px;
padding:6px 10px;font-size:13px;box-shadow:0 2px 8px rgba(0,0,0,.15);white-space:nowrap;z-index:3}
.tip b{display:block;font-size:15px}.tip .k{display:inline-block;width:14px;height:2px;background:var(--s1);vertical-align:middle;margin-right:6px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin:12px 0}
.tile{border:1px solid var(--line);border-radius:8px;padding:10px 14px}
.tile .l{color:var(--muted);font-size:13px}.tile .v{font-size:1.6em;font-weight:600;line-height:1.3}
.tile .d{font-size:13px;color:var(--muted)}
.st{display:inline-flex;align-items:center;gap:6px;font-weight:600}
.st i{width:10px;height:10px;border-radius:50%;display:inline-block;font-style:normal}
.st.good i{background:#0aac23}.st.warning i{background:#fbb315}.st.critical i{background:#dc3c3d}.st.none i{background:var(--line)}
.up{color:#006c10}.down{color:#cf222e}@media (prefers-color-scheme:dark){.up{color:#53c556}.down{color:#f85149}}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.banner{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center}
"""

RESULT_JS = r"""
(function(){
  function tipFor(wrap){var t=wrap.querySelector('.tip');if(!t){t=document.createElement('div');t.className='tip';t.hidden=true;wrap.appendChild(t);}return t;}
  function show(wrap,lines,x,y){var t=tipFor(wrap);t.textContent='';lines.forEach(function(s,i){var e=document.createElement(i?'div':'b');
    if(i===1){var k=document.createElement('span');k.className='k';e.appendChild(k);}e.appendChild(document.createTextNode(s));t.appendChild(e);});
    t.hidden=false;var r=wrap.getBoundingClientRect();var left=Math.min(x+14,r.width-t.offsetWidth-4);t.style.left=Math.max(0,left)+'px';t.style.top=Math.max(0,y-t.offsetHeight-8)+'px';}
  function hide(wrap){var t=wrap.querySelector('.tip');if(t)t.hidden=true;}
  document.querySelectorAll('.viz[data-kind=line]').forEach(function(wrap){
    var svg=wrap.querySelector('svg');var data=JSON.parse(wrap.querySelector('script').textContent);
    var pts=wrap.querySelectorAll('.pt');var xh=wrap.querySelector('.xh');
    function pick(i){var d=data[i];pts.forEach(function(p,j){p.classList.toggle('on',i===j);});
      xh.setAttribute('x1',d.x);xh.setAttribute('x2',d.x);xh.style.visibility='visible';
      var m=svg.getScreenCTM(),r=wrap.getBoundingClientRect();
      show(wrap,d.tip,d.x*m.a+m.e-r.left,d.y*m.d+m.f-r.top);}
    svg.addEventListener('pointermove',function(ev){var m=svg.getScreenCTM().inverse();var x=ev.clientX*m.a+m.e;
      var best=0;data.forEach(function(d,i){if(Math.abs(d.x-x)<Math.abs(data[best].x-x))best=i;});pick(best);});
    svg.addEventListener('pointerleave',function(){hide(wrap);xh.style.visibility='hidden';pts.forEach(function(p){p.classList.remove('on');});});
    pts.forEach(function(p,i){p.addEventListener('focus',function(){pick(i);});p.addEventListener('blur',function(){hide(wrap);});});
  });
  document.querySelectorAll('.viz [data-tip]').forEach(function(g){var wrap=g.closest('.viz');
    function on(ev){var r=wrap.getBoundingClientRect(),b=g.getBoundingClientRect();show(wrap,g.getAttribute('data-tip').split('|'),
      (ev&&ev.clientX?ev.clientX:b.left+b.width/2)-r.left,b.top-r.top);}
    g.addEventListener('pointermove',on);g.addEventListener('focus',function(){on(null);});
    g.addEventListener('pointerleave',function(){hide(wrap);});g.addEventListener('blur',function(){hide(wrap);});});
})();
"""

STATUS_UI = {
    'ok': ('good', 'Đúng tiến độ'), 'slow': ('warning', 'Chậm'), 'alert': ('critical', 'Cảnh báo'),
    'notstarted': ('none', 'Chưa bắt đầu'), 'over': ('none', 'Đã qua ngày thi'),
}


def score_target(sc, plan):
    """Target của một lần làm: mock-N → dòng /mock [khóa] N; full-K → dòng full mock thứ K; còn lại → target của ngày làm."""
    sid, row = sc['id'], None
    m = re.match(r'mock-(\d)', sid)
    if m:
        row = next((r for r in plan if r['type'] == 'mock' and re.search(rf'/mock (?:\S+ )?{m.group(1)}(?:\D|$)', r['tasks'])), None)
    elif (m := re.match(r'full-(\d+)', sid)):
        fulls = [r for r in plan if re.search(r'/mock (?:\S+ )?full', r['tasks'])]
        k = int(m.group(1)) - 1
        row = fulls[k] if 0 <= k < len(fulls) else None
    else:
        row = next((r for r in plan if r['date'] == sc['date']), None)
    return float(row['target']) if row and row.get('target') else None


def compute_status(plan, logs, scores, today):
    """Cùng quy tắc với scripts/status.ps1: nợ bài, streak, nghỉ liền, mock dưới target → ok / slow / alert."""
    start = CONFIG.get('start_date', today)
    exam = CONFIG.get('exam_date', '')
    studied = lambda d: logs.get(d, {}).get('status') in ('done', 'partial')
    rows = {r['date']: r for r in plan}
    due = [r for r in plan if r['date'] < today and r['type'] not in ('exam', 'rest')]
    done = sum(1 if logs.get(r['date'], {}).get('status') == 'done' else
               0.5 if logs.get(r['date'], {}).get('status') == 'partial' else 0 for r in due)
    backlog = [r for r in due if not studied(r['date'])]
    partial = [r for r in due if logs.get(r['date'], {}).get('status') == 'partial']
    d = date.fromisoformat(today)
    if not studied(today):
        d = d.fromordinal(d.toordinal() - 1)
    streak = 0
    while d.isoformat() >= start:
        k = d.isoformat()
        if studied(k):
            streak += 1
        elif k in rows and rows[k]['type'] != 'rest':
            break
        d = d.fromordinal(d.toordinal() - 1)
    idle, d = 0, date.fromisoformat(today)
    d = d.fromordinal(d.toordinal() - 1)
    while d.isoformat() >= start:
        k = d.isoformat()
        if studied(k):
            break
        if k in rows and rows[k]['type'] not in ('rest', 'exam'):
            idle += 1
        d = d.fromordinal(d.toordinal() - 1)
    mocks = [x for x in scores if x['type'] in ('mock', 'full')]
    behind = False
    if mocks:
        t = score_target(mocks[-1], plan)
        behind = t is not None and float(mocks[-1]['score_pct']) < t
    left = (date.fromisoformat(exam) - date.fromisoformat(today)).days if exam else None
    if left is not None and left < 0:
        key = 'over'
    elif today < start:
        key = 'notstarted'
    elif len(backlog) >= 3 or idle >= 3:
        key = 'alert'
    elif backlog or behind:
        key = 'slow'
    else:
        key = 'ok'
    minutes_plan = sum(int(r['minutes'] or 0) for r in due)
    minutes_real = sum(int(logs[r['date']]['minutes'] or 0) for r in due if r['date'] in logs and logs[r['date']].get('minutes'))
    nxt = next((r for r in plan if r['date'] >= today and (r['type'] == 'mock' or re.search(r'/mock (?:\S+ )?full', r['tasks']))), None)
    return {'key': key, 'due': len(due), 'done': done, 'backlog': backlog, 'partial': partial, 'streak': streak,
            'idle': idle, 'behind': behind, 'left': left, 'start': start, 'exam': exam,
            'minutes_plan': minutes_plan, 'minutes_real': minutes_real, 'next_mock': nxt}


def status_badge(st):
    cls, label = STATUS_UI[st['key']]
    return f'<span class="st {cls}"><i></i>{label}</span>'


def trend_of(scores):
    """Xu hướng = TB 3 lần gần nhất − TB 3 lần trước đó (bỏ retake); cần ≥ 4 lần."""
    vals = [float(x['score_pct']) for x in scores if x['type'] != 'retake']
    if len(vals) < 4:
        return None
    last, prev = vals[-3:], vals[-6:-3]
    delta = sum(last) / len(last) - sum(prev) / len(prev)
    arrow, cls, label = (('↑', 'up', 'tiến bộ') if delta >= 3 else ('↓', 'down', 'giảm') if delta <= -3
                         else ('→', '', 'đi ngang'))
    return {'delta': delta, 'arrow': arrow, 'cls': cls, 'label': label,
            'last': sum(last) / len(last), 'prev': sum(prev) / len(prev)}


def result_files(scores):
    """Ghép mỗi dòng scores.csv với file result tương ứng: lần làm thứ n của cùng id → <id>.result(.md|-n.md)."""
    seen, out = {}, []
    for sc in scores:
        n = seen.get(sc['id'], 0) + 1
        seen[sc['id']] = n
        name = f'{sc["id"]}.result.md' if n == 1 else f'{sc["id"]}.result-{n}.md'
        hit = sorted((COURSE_DIR / 'exams').glob(f'*/{name}'))
        out.append(hit[0] if hit else None)
    return out


def parse_result_topics(path):
    """Đọc bảng '| Domain | Chủ đề | Số câu | Đúng | % |' trong result.md (do ccd-grader ghi)."""
    rows, inside = [], False
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('#'):
            inside = 'Thống kê' in line
            continue
        if not inside or not line.startswith('|'):
            continue
        cells = [c.strip().strip('*') for c in line.strip().strip('|').split('|')]
        if len(cells) < 4 or not re.fullmatch(r'\d+', cells[2] or '') or not re.fullmatch(r'\d+', cells[3] or ''):
            continue
        rows.append((cells[0], cells[1], int(cells[2]), int(cells[3])))
    return rows


def svg_line(scores, plan, pass_pct):
    """Đường điểm qua các lần làm (một series), mốc đậu, tooltip + crosshair, nhãn ở điểm cuối."""
    W, H, ml, mr, mt, mb = 880, 260, 44, 92, 14, 34
    pw, ph = W - ml - mr, H - mt - mb
    n = len(scores)
    xs = [ml + (pw * i / (n - 1) if n > 1 else pw / 2) for i in range(n)]
    y = lambda v: mt + ph * (1 - v / 100)
    parts = []
    for v in range(0, 101, 20):
        parts.append(f'<line class="{"base" if v == 0 else "grid"}" x1="{ml}" x2="{W - mr}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                     f'<text class="axis" x="{ml - 8}" y="{y(v) + 4:.1f}" text-anchor="end">{v}%</text>')
    parts.append(f'<line class="ref" x1="{ml}" x2="{W - mr}" y1="{y(pass_pct):.1f}" y2="{y(pass_pct):.1f}"/>'
                 f'<text class="axis" x="{ml + 6}" y="{y(pass_pct) - 6:.1f}">Đậu ≈{pass_pct:g}%</text>')
    step = max(1, -(-n // 12))
    for i, sc in enumerate(scores):
        if i % step == 0 or i == n - 1:
            parts.append(f'<text class="axis" x="{xs[i]:.1f}" y="{H - mb + 18}" text-anchor="middle">'
                         f'{sc["date"][8:]}/{sc["date"][5:7]}</text>')
    pts = [(xs[i], y(float(sc['score_pct']))) for i, sc in enumerate(scores)]
    if n > 1:
        parts.append('<path class="line" d="' + ' '.join(f'{"M" if i == 0 else "L"}{x:.1f},{yy:.1f}' for i, (x, yy) in enumerate(pts)) + '"/>')
    parts.append(f'<line class="xh" x1="0" x2="0" y1="{mt}" y2="{H - mb}" style="visibility:hidden"/>')
    data = []
    for i, sc in enumerate(scores):
        x, yy = pts[i]
        t = score_target(sc, plan)
        verdict = '' if t is None else (' · đạt target' if float(sc['score_pct']) >= t else ' · chưa đạt target')
        tip = [f'{float(sc["score_pct"]):g}%', f'{sc["id"]} · {sc["date"][8:]}/{sc["date"][5:7]} · {sc["correct"]}/{sc["total"]} câu',
               f'target {t:g}%{verdict}' if t is not None else f'loại: {sc["type"]}']
        data.append({'x': round(x, 1), 'y': round(yy, 1), 'tip': tip})
        parts.append(f'<circle class="pt" r="4" cx="{x:.1f}" cy="{yy:.1f}" tabindex="0" aria-label="{html.escape(" · ".join(tip))}"/>')
    lx, ly = pts[-1]
    parts.append(f'<text class="val" x="{lx + 10:.1f}" y="{ly + 4:.1f}">{float(scores[-1]["score_pct"]):g}%</text>')
    data_json = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    return (f'<div class="viz" data-kind="line"><svg viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="Điểm qua các lần làm quiz và mock">{"".join(parts)}</svg>'
            f'<script type="application/json">{data_json}</script></div>')


def svg_domain_bars(rows, pass_pct):
    """% đúng tích lũy theo domain: thanh ngang một màu, giá trị ở đầu thanh, mốc đậu."""
    W, row_h, bar_h, x0, mr = 880, 30, 16, 250, 120
    bw = W - x0 - mr
    H = row_h * len(rows) + 24
    parts = [f'<line class="base" x1="{x0}" x2="{x0}" y1="0" y2="{H - 24}"/>']
    px = x0 + bw * pass_pct / 100
    parts.append(f'<line class="ref" x1="{px:.1f}" x2="{px:.1f}" y1="0" y2="{H - 24}"/>'
                 f'<text class="axis" x="{px:.1f}" y="{H - 6}" text-anchor="middle">Đậu ≈{pass_pct:g}%</text>')
    for i, (code, name, weight, att, cor) in enumerate(rows):
        cy = i * row_h + row_h / 2
        parts.append(f'<text class="lbl" x="{x0 - 10}" y="{cy + 4:.1f}" text-anchor="end">{html.escape(code)} · {weight}%</text>')
        if not att:
            parts.append(f'<text class="axis" x="{x0 + 8}" y="{cy + 4:.1f}">chưa có dữ liệu</text>')
            continue
        pct = 100 * cor / att
        w = max(bw * pct / 100, 2)
        r = min(4, w)
        top, bot = cy - bar_h / 2, cy + bar_h / 2
        path = (f'M{x0},{top:.1f} H{x0 + w - r:.1f} Q{x0 + w:.1f},{top:.1f} {x0 + w:.1f},{top + r:.1f} '
                f'V{bot - r:.1f} Q{x0 + w:.1f},{bot:.1f} {x0 + w - r:.1f},{bot:.1f} H{x0} Z')
        tip = f'{pct:.0f}%|{code} — {name}|{cor}/{att} câu đúng · trọng số {weight}%'
        parts.append(f'<g tabindex="0" data-tip="{html.escape(tip)}"><rect x="{x0}" y="{cy - row_h / 2:.1f}" width="{bw}" '
                     f'height="{row_h}" fill="transparent"/><path class="bar" d="{path}"/>'
                     f'<text class="val" x="{x0 + w + 8:.1f}" y="{cy + 4:.1f}">{pct:.0f}% ({cor}/{att})</text></g>')
    return (f'<div class="viz"><svg viewBox="0 0 {W} {H}" role="img" aria-label="Tỉ lệ đúng theo domain">'
            f'{"".join(parts)}</svg></div>')


def readiness(stats):
    """Σ trọng số × % đúng trên các domain đã có dữ liệu; kèm độ phủ trọng số."""
    weights = {k: v for k, v in CONFIG.get('section_weights', {}).items() if v}
    agg = {}
    for r in stats.values():
        a = agg.setdefault(r['section'], [0, 0])
        a[0] += int(r['attempted'] or 0)
        a[1] += int(r['correct'] or 0)
    covered = {k: w for k, w in weights.items() if agg.get(k, [0])[0] > 0}
    if not covered:
        return None
    est = sum(w * agg[k][1] / agg[k][0] for k, w in covered.items()) / sum(covered.values()) * 100
    coverage = 100 * sum(covered.values()) / sum(weights.values())
    P = float(CONFIG.get('exam_format', {}).get('pass_score_pct', 72))
    level = ('Chưa sẵn sàng' if est < P - 7 else 'Sát ngưỡng đậu' if est < P else
             'Khá, cần củng cố' if est < P + 10 else 'Sẵn sàng')
    return {'est': est, 'coverage': coverage, 'level': level, 'agg': agg}


def status_banner(st):
    left = f'còn {st["left"]} ngày' if st['left'] is not None and st['left'] >= 0 else ''
    return (f'<div class="task banner">{status_badge(st)}<span>{left}</span>'
            f'<span>bám kế hoạch {st["done"]:g}/{st["due"]} buổi</span><span>nợ {len(st["backlog"])} buổi</span>'
            f'<span>streak {st["streak"]} ngày</span><a href="results.html">📊 Xem kết quả &amp; tiến bộ →</a></div>')


def tile(label, value, detail=''):
    return (f'<div class="tile"><div class="l">{label}</div><div class="v">{value}</div>'
            f'{f"<div class=d>{detail}</div>" if detail else ""}</div>')


def today_ck(c, base, r, today):
    """Cổng, bảng Hôm nay: nút ✅ Check-in khi agenda của buổi đã xong; chưa xong thì hiện tiến độ agenda."""
    states, complete = agenda_status(c.dir, today, r['tasks'])
    if complete:
        return f'<a class="ckbtn" href="{base}index.html#checkin={today}">✅ Check-in</a>'
    return f'<a href="{base}index.html" class="muted">agenda {sum(map(bool, states))}/{len(states)}</a>'


def build_results(plan, logs, scores, today):
    stats = {r['topic']: r for r in read_csv('progress/topic-stats.csv')}
    st = compute_status(plan, logs, scores, today)
    P = float(CONFIG.get('exam_format', {}).get('pass_score_pct', 72))
    graded = [x for x in scores if x['type'] != 'retake']  # biểu đồ bỏ retake (đã biết đáp án); bảng vẫn liệt kê
    real = [x for x in scores if x['type'] != 'retake']
    tot_c = sum(int(x['correct'] or 0) for x in real)
    tot_n = sum(int(x['total'] or 0) for x in real)
    tr = trend_of(scores)
    rd = readiness(stats)

    # --- ô số liệu
    adherence = f'{round(100 * st["done"] / st["due"])}%' if st['due'] else '—'
    tiles = [
        tile('Trạng thái', status_badge(st), (f'mock gần nhất dưới target' if st['behind'] else '')),
        tile('Ngày thi', st['exam'][8:] + '/' + st['exam'][5:7] if st['exam'] else '—',
             f'còn {st["left"]} ngày' if st['left'] is not None and st['left'] >= 0 else
             (f'bắt đầu {st["start"]}' if st['key'] == 'notstarted' else '')),
        tile('Bám kế hoạch', adherence, f'{st["done"]:g}/{st["due"]} buổi · {st["minutes_real"]}/{st["minutes_plan"]} phút'),
        tile('Nợ bài', str(len(st['backlog'])), f'làm dở {len(st["partial"])} · nghỉ liền {st["idle"]} ngày'),
        tile('Streak', f'{st["streak"]} ngày'),
        tile('Tỉ lệ đúng tích lũy', f'{100 * tot_c / tot_n:.0f}%' if tot_n else '—', f'{tot_c}/{tot_n} câu · {len(real)} bài'),
        tile('Xu hướng điểm', f'<span class="{tr["cls"]}">{tr["arrow"]} {tr["delta"]:+.0f}</span>' if tr else '—',
             f'TB 3 bài gần nhất {tr["last"]:.0f}% so với {tr["prev"]:.0f}%' if tr else 'cần ≥ 4 bài'),
        tile('Mức sẵn sàng (ước lượng)', f'{rd["est"]:.0f}%' if rd else '—',
             (f'{rd["level"]} · dựa trên {rd["coverage"]:.0f}% trọng số có dữ liệu' if rd and rd['coverage'] >= 50
              else f'chưa đủ dữ liệu ({rd["coverage"]:.0f}% trọng số)' if rd else 'chưa có bài nào')),
    ]
    nm = st['next_mock']
    head = (f'<h1>📊 Kết quả &amp; trạng thái {SHORT}</h1>'
            f'<p class="muted">Cập nhật {today} · đậu ≈{P:g}% (quy đổi gần đúng từ scaled 720) · mục tiêu mock ≥ {CONFIG.get("target_mock_pct", 80)}%'
            + (f' · mock kế tiếp <b>{nm["date"][8:]}/{nm["date"][5:7]}</b> {html.escape(nm["title"])} (≥ {nm["target"]}%)' if nm else '')
            + '</p>' f'<div class="tiles">{"".join(tiles)}</div>')

    # --- điểm qua các lần làm
    files = result_files(scores)
    rows, prev = [], None
    for sc, f in zip(scores, files):
        v = float(sc['score_pct'])
        t = score_target(sc, plan)
        delta = '' if prev is None else (f'<span class="{"up" if v - prev > 0 else "down" if v - prev < 0 else ""}">'
                                         f'{"↑" if v > prev else "↓" if v < prev else "→"} {v - prev:+.0f}</span>')
        if sc['type'] != 'retake':
            prev = v
        verdict = ('<span class="muted">—</span>' if t is None else
                   '<span class="st good"><i></i>Đạt</span>' if v >= t else '<span class="st warning"><i></i>Chưa đạt</span>')
        link = (f'<a href="exams/{f.name[:-3]}.html">{html.escape(sc["id"])}</a>' if f else html.escape(sc['id']))
        topics = 'ALL' if sc['topics'] == 'ALL' else html.escape(sc['topics'].replace(';', ' · '))
        rows.append(f'<tr><td>{sc["date"][8:]}/{sc["date"][5:7]}</td><td>{html.escape(sc["type"])}</td><td>{link}</td>'
                    f'<td class="small">{topics}</td><td class="num"><b>{v:g}%</b> ({sc["correct"]}/{sc["total"]})</td>'
                    f'<td class="num">{delta}</td><td class="num">{f"{t:g}%" if t is not None else "—"}</td><td>{verdict}</td>'
                    f'<td class="muted">{html.escape(sc.get("weak_topics", "").replace(";", " · "))}</td></tr>')
    if graded:
        chart = (f'<h2>Điểm qua các lần làm</h2><p class="muted">Mỗi điểm là một bài quiz / mock đã chấm, theo thứ tự làm (không tính làm lại đề cũ). '
                 f'Di chuột hoặc Tab để xem chi tiết.</p>{svg_line(graded, plan, P)}')
        table = ('<table><thead><tr><th>Ngày</th><th>Loại</th><th>Đề</th><th>Chủ đề</th><th>Điểm</th>'
                 '<th>Δ lần trước</th><th>Target</th><th>Kết quả</th><th>Chủ đề yếu</th></tr></thead>'
                 f'<tbody>{"".join(reversed(rows))}</tbody></table>')
    else:
        chart = '<h2>Điểm qua các lần làm</h2><p class="muted">Chưa có bài nào được chấm.</p>'
        table = ''

    # --- theo domain
    agg = rd['agg'] if rd else {}
    drows = [(code, sec['name'], sec['weight'], agg.get(code, [0, 0])[0], agg.get(code, [0, 0])[1])
             for code, sec in sorted(CONFIG.get('sections', {}).items(), key=lambda kv: kv[1].get('no', 99)) if sec.get('weight')]
    domains = (f'<h2>Tỉ lệ đúng theo domain</h2><p class="muted">Cộng dồn mọi bài (không tính retake), từ '
               f'<code>progress/topic-stats.csv</code>.</p>{svg_domain_bars(drows, P)}')

    # --- tiến bộ theo chủ đề qua các lần làm
    hist = {}
    for sc, f in zip(scores, files):
        if not f or sc['type'] == 'retake':
            continue
        for dom, topic, n, c in parse_result_topics(f):
            hist.setdefault(topic, []).append((sc['date'], sc['id'], c, n))
    trows = []
    order = sorted(TOPICS, key=lambda t: (
        int(stats.get(t[0], {}).get('accuracy_pct') or 101) if stats.get(t[0], {}).get('attempted') not in (None, '', '0') else 102))
    for topic, sec in order:
        s_ = stats.get(topic, {})
        att = int(s_.get('attempted') or 0)
        h = hist.get(topic, [])
        seq = ' → '.join(f'{round(100 * c / n)}%' for _, _, c, n in h if n) if h else ''
        if len(h) >= 2:
            first, last = 100 * h[0][2] / h[0][3], 100 * h[-1][2] / h[-1][3]
            d = last - first
            prog = (f'<span class="up">↑ tiến bộ {d:+.0f}</span>' if d >= 10 else
                    f'<span class="down">↓ giảm {d:+.0f}</span>' if d <= -10 else f'→ ổn định ({d:+.0f})')
        elif len(h) == 1:
            prog = '<span class="muted">1 lần</span>'
        else:
            prog = '<span class="muted">chưa làm</span>' if not att else '<span class="muted">—</span>'
        acc = f'<b>{s_["accuracy_pct"]}%</b> ({s_["correct"]}/{att})' if att else '<span class="muted">—</span>'
        trows.append(f'<tr><td>{html.escape(topic)}</td><td><span class="badge">{sec}</span></td>'
                     f'<td class="num">{acc}</td><td class="num">{len(h) or ""}</td><td>{html.escape(seq)}</td><td>{prog}</td>'
                     f'<td class="muted">{s_.get("last_date", "")}</td></tr>')
    topics_html = ('<h2>Tiến bộ theo chủ đề</h2><p class="muted">Yếu nhất lên đầu. "Các lần" lấy từ bảng thống kê chủ đề '
                   'trong từng file kết quả; tiến bộ so lần đầu với lần gần nhất (±10 điểm).</p>'
                   '<table><thead><tr><th>Chủ đề</th><th>Domain</th><th>% đúng tích lũy</th><th>Số bài</th>'
                   f'<th>Các lần</th><th>Tiến bộ</th><th>Lần cuối</th></tr></thead><tbody>{"".join(trows)}</tbody></table>')

    # --- nợ bài & check-in gần đây
    def debt_act(r):
        states, complete = agenda_status(COURSE_DIR, r['date'], r['tasks'])
        return (f'<a class="ckbtn" href="index.html#checkin={r["date"]}">✅ Check-in</a>' if complete else
                f'<span class="muted">agenda {sum(map(bool, states))}/{len(states)} — tick ở <a href="index.html">trang lịch</a></span>')
    debt = ''.join(f'<li>{r["date"][8:]}/{r["date"][5:7]} · {tx(r["title"])} · {debt_act(r)}</li>'
                   for r in st['backlog'])
    recent = sorted(logs.values(), key=lambda r: r['date'])[-10:]
    mark = {'done': ('good', 'done'), 'partial': ('warning', 'partial'), 'skipped': ('critical', 'skipped')}
    lrows = ''.join(f'<tr><td>{r["date"][8:]}/{r["date"][5:7]}</td><td><span class="st {mark.get(r["status"], ("none", ""))[0]}"><i></i>'
                    f'{html.escape(r["status"])}</span></td><td class="num">{r.get("minutes", "")}′</td>'
                    f'<td class="num">{r.get("confidence", "")}</td><td>{html.escape(r.get("completed_tasks", ""))}</td></tr>'
                    for r in reversed(recent))
    progress_html = ('<h2>Nợ bài & check-in gần đây</h2>'
                     + (f'<ul>{debt}</ul>' if debt else '<p class="muted">Không có nợ bài.</p>')
                     + (f'<table><thead><tr><th>Ngày</th><th>Trạng thái</th><th>Phút</th><th>Mức hiểu</th><th>Đã làm</th></tr></thead>'
                        f'<tbody>{lrows}</tbody></table>' if lrows else ''))

    body = head + chart + table + domains + topics_html + progress_html
    out = (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>Kết quả {SHORT}</title><style>{CSS}{RESULT_CSS}</style></head><body>{nav_html(0)}'
           f'<main>{body}</main><script>{RESULT_JS}</script></body></html>')
    (OUT / 'results.html').write_text(out, encoding='utf-8')
    return st


# ---------- cổng tổng hợp mọi khóa: courses/index.html ----------

def course_summary(course, today):
    """Số liệu ngắn cho thẻ khóa trên cổng (đọc trực tiếp CSV của khóa)."""
    use_course(course)
    plan = read_csv('plan/schedule.csv')
    logs = {r['date']: r for r in read_csv('progress/log.csv')}
    scores = read_csv('progress/scores.csv')
    st = compute_status(plan, logs, scores, today)
    due, done, backlog = st['due'], st['done'], st['backlog']
    noted = sum((NOTES / f'{slug(t)}.md').exists() for t, _ in TOPICS)
    cards = sum(1 for line in FLASH_SRC.read_text(encoding='utf-8-sig').splitlines()
                if line.startswith('Q:')) if FLASH_SRC.exists() else 0
    return {
        'plan': plan, 'today_row': next((r for r in plan if r['date'] == today), None), 'status': st,
        'today_entry': logs.get(today), 'due': due, 'done': done, 'backlog': backlog,
        'scores': scores, 'noted': noted, 'cards': cards, 'exams': len(exam_files()),
        'built': (OUT / 'index.html').exists(),
    }


REFRESH_JS = r"""
// Nút 🔄 Cập nhật trang: server cục bộ chạy lại export_notes_html.py (khóa của trang, hoặc mọi khóa đang học + cổng), rồi tải lại
(() => {
  const btn = document.getElementById('refresh');
  if (!btn) return;
  btn.addEventListener('click', async () => {
    const say = (t, cls) => { const m = document.getElementById('msg'); if (m) { m.textContent = t; m.className = cls || 'muted'; } };
    if (!Saver.HTTP) { say('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án, trang sẽ tự chuyển sang.', 'warn'); return; }
    btn.disabled = true; say('Đang xuất lại trang…');
    try {
      const r = await fetch('/api/export', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({course: btn.dataset.course || ''})});
      let j = {}; try { j = await r.json(); } catch (e) {}
      if (!r.ok || !j.ok) throw new Error(j.error || `HTTP ${r.status}`);
      say('✓ Đã cập nhật, đang tải lại…', 'ok'); setTimeout(() => location.reload(), 400);
    } catch (e) { say('⚠ ' + e.message, 'bad'); btn.disabled = false; }
  });
})();
"""

PORTAL_JS = r"""
const D = {page: 'index.html', course: ''};
const $ = id => document.getElementById(id);
const setMsg = (t, cls) => { $('msg').textContent = t; $('msg').className = cls || 'muted'; };
const esc = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const md = t => esc(t).replace(/^#{1,4} (.*)$/gm, '<b>$1</b>').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`\n]+)`/g, '<code>$1</code>');
const lastJob = sessionStorage.getItem('ccd-portal-job') || '';
const KIND_NAME = {plan: 'Lập lịch', activate: 'Khởi động', examdate: 'Chốt ngày thi', applyplan: 'Áp dụng lịch mới'};
const COURSES = [...new Set([...document.querySelectorAll('form.setup, form.cset')].map(f => f.dataset.course)
  .concat(lastJob ? [lastJob.split('|')[0]] : []))];
let polling = null, watching = new Set();
async function api(course, kind, body) {
  const r = await fetch(`/api/${encodeURIComponent(course)}/${kind}`, body ? {method: 'POST',
    headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {cache: 'no-store'});
  let j = {}; try { j = await r.json(); } catch (e) {}
  if (!r.ok || !j.ok) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
}
function showOut(j) {
  $('out').hidden = false;
  $('outt').textContent = `${j.course} · ${KIND_NAME[j.kind] || j.kind} · ${j.state === 'done' ? '✓ xong' : '✗ chưa xong'}`;
  $('outb').innerHTML = md(j.output || '') + (j.error ? `\n<span class="bad">${esc(j.error)} — log: ${esc(j.log)}</span>` : '');
}
async function poll() {
  let all = [];
  for (const c of COURSES) { try { all = all.concat((await api(c, 'job')).jobs); } catch (e) {} }
  const mine = all.filter(j => j.kind in KIND_NAME);
  const fin = mine.filter(j => j.state !== 'running' && watching.has(j.course + j.kind));
  if (fin.length) { sessionStorage.setItem('ccd-portal-job', fin[0].course + '|' + fin[0].kind); location.reload(); return; }
  const run = all.find(j => j.state === 'running');
  document.querySelectorAll('button.pjob').forEach(b => {
    const j = mine.find(x => x.course === b.closest('form').dataset.course && x.kind === b.dataset.kind);
    b.dataset.label = b.dataset.label || b.textContent;
    if (j && j.state === 'running') { b.disabled = true; b.textContent = `⏳ ${Math.max(0, Math.round((Date.now() / 1000 - j.started) / 60))}′`; watching.add(j.course + j.kind); }
    else { b.disabled = b.dataset.off === '1'; b.textContent = b.dataset.label; }
  });
  if (run) setMsg(`⏳ Claude Code đang chạy ${run.kind} cho ${run.course}… có thể đóng trang, quay lại sau.`);
  const last = mine.filter(j => j.finished).sort((x, y) => y.finished - x.finished)[0];
  if (last && (lastJob === last.course + '|' + last.kind || Date.now() / 1000 - last.finished < 900)) showOut(last);
  if (run && !polling) polling = setInterval(poll, 6000);
  if (!run && polling) { clearInterval(polling); polling = null; }
}
document.addEventListener('submit', async e => {
  if (e.target.closest('form.cset')) { e.preventDefault(); return; }
  const f = e.target.closest('form.setup'); if (!f) return;
  e.preventDefault();
  if (!Saver.HTTP) { setMsg('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.', 'warn'); return; }
  setMsg('Đang lưu…');
  try {
    const j = await api(f.dataset.course, 'course', {start_date: f.start.value, exam_date: f.exam.value, tentative: f.tent.checked});
    setMsg(`✓ ${f.dataset.course}: bắt đầu ${j.start_date}, thi ${j.exam_date}${j.tentative ? ' (tạm đặt)' : ''}.` +
      (j.replan_needed ? ' Lịch hiện có không còn khớp — bấm “🗓 Lập lịch” để lập lại.' : ''), 'ok');
    setTimeout(() => location.reload(), 1200);
  } catch (err) { setMsg('Không lưu được: ' + err.message, 'bad'); }
});
document.addEventListener('click', async e => {
  const d = e.target.closest('button.pdis');
  if (d) {
    const c = d.closest('form').dataset.course;
    if (!confirm(`Bỏ lịch đề xuất của ${c}? Lịch hiện tại giữ nguyên.`)) return;
    try { await api(c, 'discard', {}); setMsg(`Đã bỏ lịch đề xuất của ${c}.`, 'ok'); setTimeout(() => location.reload(), 900); }
    catch (err) { setMsg('Không bỏ được: ' + err.message, 'bad'); }
    return;
  }
  const b = e.target.closest('button.pjob'); if (!b || b.disabled) return;
  if (!Saver.HTTP) { setMsg('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.', 'warn'); return; }
  const f = b.closest('form'), c = f.dataset.course, kind = b.dataset.kind, body = {kind, key: 'course'};
  let ask;
  if (kind === 'plan') ask = `Nhờ Claude Code lập lịch đề xuất cho ${c}? (ghi schedule.proposed.csv, chưa áp dụng; vài phút, dùng hạn mức Claude Code)`;
  else if (kind === 'activate') ask = `${b.dataset.label || b.textContent} cho ${c}?\nBấm OK nghĩa là bạn xác nhận áp dụng lịch đề xuất (nếu có) và đổi khóa sang active.`;
  else if (kind === 'examdate') {
    body.date = f.exam.value;
    ask = body.date === f.exam.defaultValue
      ? `Chốt ngày thi ${body.date} cho ${c} (bỏ “tạm đặt”)? Lịch không đổi.`
      : `Đổi ngày thi ${c} từ ${f.exam.defaultValue} sang ${body.date}?\nClaude sẽ chốt ngày và lập lịch đề xuất mới — lịch hiện tại chưa đổi cho tới khi bạn bấm “Áp dụng lịch mới”.`;
  } else if (kind === 'applyplan') ask = `Áp dụng lịch đề xuất cho ${c}?\nBấm OK nghĩa là bạn xác nhận thay schedule.csv (bản cũ được sao lưu).`;
  if (!confirm(ask + '\nDùng hạn mức Claude Code của bạn.')) return;
  try { await api(c, 'job', body); setMsg(`Đã gửi cho Claude Code (${c}).`); poll(); }
  catch (err) { setMsg('Không gửi được: ' + err.message, 'bad'); }
});
// ---- Hồ sơ người học: khởi tạo / sửa trên web (POST /api/learner → learner.md + learner.json) ----
if ($('profsave')) $('profsave').addEventListener('click', async () => {
  if (!Saver.HTTP) { setMsg('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án, trang sẽ tự chuyển sang.', 'warn'); return; }
  const f = $('prof'), v = n => f.elements[n] ? f.elements[n].value.trim() : '';
  const profile = {};
  f.querySelectorAll('textarea').forEach(t => { profile[t.name] = t.value.trim(); });
  if (!Object.values(profile).some(Boolean)) { setMsg('Hãy mô tả ít nhất một mục của hồ sơ.', 'warn'); return; }
  const body = {profile, languages: {lesson: v('lesson'), quiz: v('quiz'), flashcard: v('flashcard')},
    weekday_minutes: v('weekday_minutes'), weekend_minutes: v('weekend_minutes'), weekday_cap: v('weekday_cap'),
    weekend_cap: v('weekend_cap'), reminder_time: v('reminder_time'), timezone: v('timezone')};
  $('profsave').disabled = true; setMsg('Đang lưu hồ sơ…');
  try {
    const r = await fetch('/api/learner', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    let j = {}; try { j = await r.json(); } catch (e) {}
    if (!r.ok || !j.ok) throw new Error(j.error || `HTTP ${r.status}`);
    setMsg('✓ Đã lưu hồ sơ. Mở phiên Claude Code mới để Claude dùng hồ sơ này.', 'ok');
    setTimeout(() => location.reload(), 1200);
  } catch (e) { setMsg('Chưa lưu được: ' + e.message, 'bad'); $('profsave').disabled = false; }
});
// ---- Sao lưu dữ liệu cá nhân sang repo private (GET/POST /api/data → scripts/data_sync.py) ----
async function dataLoad() {
  if (!$('datainfo')) return;
  if (!Saver.HTTP) { $('datainfo').textContent = 'Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.'; return; }
  try {
    const r = await fetch('/api/data', {cache: 'no-store'}); const j = await r.json();
    if (!j.ok) throw new Error(j.error || `HTTP ${r.status}`);
    $('datainit').hidden = j.connected; $('dataops').hidden = !j.connected;
    if (!j.connected) {
      $('datainfo').innerHTML = '<span class="bad">⚠ Chưa kết nối repo dữ liệu private — lịch, điểm, bài học chỉ nằm trên máy này, ' +
        'mất máy là mất dữ liệu.</span>';
      return;
    }
    const last = j.last ? new Date(j.last).toLocaleString() : 'chưa có';
    if (!j.reachable) {
      $('datainfo').innerHTML = `<span class="bad">⚠ Không liên kết được repo dữ liệu <code>${esc(j.remote || '(chưa có URL)')}</code>: ` +
        `${esc(j.reach_error)}. Sẽ không commit / sao lưu gì cho tới khi sửa.</span> · lần sao lưu gần nhất: ${esc(last)}`;
      $('datapush').disabled = $('datapull').disabled = true;
      return;
    }
    $('datapush').disabled = $('datapull').disabled = false;
    $('datainfo').innerHTML = `Repo: <code>${esc(j.remote)}</code> · lần sao lưu gần nhất: ${esc(last)} · ` +
      (j.pending ? `<span class="warn"><b>${j.pending}</b> file chưa sao lưu</span>` : '<span class="ok">✓ đã sao lưu hết</span>');
  } catch (e) { $('datainfo').innerHTML = `<span class="bad">Không đọc được trạng thái sao lưu: ${esc(e.message)}</span>`; }
}
async function dataDo(action, url, btn, ask) {
  if (!Saver.HTTP) { setMsg('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.', 'warn'); return; }
  if (ask && !confirm(ask)) return;
  btn.disabled = true; setMsg('Đang chạy… (có thể mất vài chục giây)');
  try {
    const r = await fetch('/api/data', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({action, url})});
    let j = {}; try { j = await r.json(); } catch (e) {}
    if (!r.ok || !j.ok) throw new Error(j.error || `HTTP ${r.status}`);
    setMsg('✓ ' + (j.message || 'xong'), 'ok');
    if (action === 'clone' || action === 'init' || action === 'pull' || j.pulled) { setTimeout(() => location.reload(), 1200); return; }
  } catch (e) { setMsg('⚠ ' + e.message, 'bad'); }
  btn.disabled = false; dataLoad();
}
// Kết nối lần đầu: kiểm tra repo trước (rỗng / dữ liệu hợp lệ / không phù hợp), người học xác nhận rồi mới kết nối
async function dataConnect(action, url, btn) {
  if (!Saver.HTTP) { setMsg('Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.', 'warn'); return; }
  if (!url) { setMsg('Nhập URL repo dữ liệu private.', 'warn'); return; }
  btn.disabled = true; setMsg('Đang kiểm tra repo…');
  let j = {};
  try {
    const r = await fetch('/api/data', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({action: 'check', url})});
    try { j = await r.json(); } catch (e) {}
    if (!r.ok || !j.ok) throw new Error(j.error || `HTTP ${r.status}`);
  } catch (e) { setMsg('⚠ ' + e.message, 'bad'); btn.disabled = false; return; }
  btn.disabled = false; setMsg('');
  const ask = j.kind === 'data'
    ? `Repo có ${j.summary}.\n\nKéo dữ liệu này về máy và đồng bộ?\n- File chỉ có trên repo → tải về.\n` +
      '- File có ở cả hai nơi mà khác nhau → GIỮ BẢN TRÊN MÁY (file mẫu trống do lần khởi tạo tạo ra thì lấy bản trên repo).\n' +
      '- Dữ liệu trên máy rồi được sao lưu lên repo.'
    : `Repo hợp lệ: ${j.summary}.\n\nSao lưu toàn bộ dữ liệu học trên máy lên đó?\nChỉ dùng repo PRIVATE của riêng bạn.`;
  dataDo(action, url, btn, ask);
}
if ($('dataclone')) $('dataclone').addEventListener('click', e => dataConnect('clone', $('dataurl0').value.trim(), e.target));
if ($('datainitgo')) $('datainitgo').addEventListener('click', e => dataConnect('init', $('dataurl').value.trim(), e.target));
if ($('datapush')) $('datapush').addEventListener('click', e => dataDo('push', '', e.target));
if ($('datapull')) $('datapull').addEventListener('click', e => dataDo('pull', '', e.target,
  'Đồng bộ hai chiều với repo private?\nDữ liệu mới từ máy khác được kéo về; cùng một file sửa ở cả hai nơi thì giữ bản trên máy này.'));
if ($('datare')) $('datare').addEventListener('click', dataLoad);
// ---- Đồng bộ GitHub: commit phần dùng chung (git_sync.py), dữ liệu cá nhân bị .gitignore loại ----
let GIT = null;
function gitButton() {
  const push = $('gitpush').checked;
  $('gitgo').disabled = !GIT || GIT.busy || GIT.blocked.length > 0 || !(GIT.changes.length || (push && GIT.ahead));
  $('gitgo').textContent = push ? '⬆ Commit & push' : '💾 Commit';
}
async function gitLoad() {
  if (!Saver.HTTP) { $('gitinfo').textContent = 'Cần chế độ lưu (server cục bộ) — mở một phiên Claude Code trong dự án.'; return; }
  try {
    const r = await fetch('/api/git', {cache: 'no-store'}); const j = await r.json();
    if (!j.ok) throw new Error(j.error || `HTTP ${r.status}`);
    GIT = j;
    const n = j.changes.length;
    $('gitinfo').innerHTML = `Nhánh <b>${esc(j.branch)}</b>` +
      (j.upstream ? ` → <code>${esc(j.upstream)}</code> · ${j.ahead} commit chưa push` +
        (j.behind ? ` · <span class="warn">remote mới hơn ${j.behind} commit — pull trong terminal trước khi push</span>` : '')
        : (j.remote ? ' · chưa có upstream (push lần đầu sẽ đặt upstream origin)' : ' · <span class="warn">chưa có remote</span>')) +
      ` · <b>${n}</b> file thay đổi` +
      (j.blocked.length ? ` · <span class="bad">⛔ ${j.blocked.length} file cá nhân / bí mật bị chặn — không commit được</span>` : '') +
      (j.busy ? ' · <span class="bad">đang merge / rebase</span>' : '');
    $('gitlist').innerHTML = j.changes.map(c => `<li><code>${esc(c.code)}</code> ${esc(c.path)}` +
      (j.blocked.includes(c.path) ? ' <span class="bad">⛔ cá nhân</span>' : '') + '</li>').join('') ||
      '<li class="muted">Không có thay đổi.</li>';
    gitButton();
  } catch (e) { $('gitinfo').innerHTML = `<span class="bad">Không đọc được trạng thái git: ${esc(e.message)}</span>`; }
}
const HAS_GIT = !!$('gitgo');   // khung 🔁 chỉ có trên máy maintainer (learner.json → learner.maintainer)
if (HAS_GIT) $('gitpush').addEventListener('change', gitButton);
if (HAS_GIT) $('gitre').addEventListener('click', gitLoad);
if (HAS_GIT) $('gitgo').addEventListener('click', async () => {
  if (!GIT) return;
  const push = $('gitpush').checked;
  const ask = (GIT.changes.length ? `Commit ${GIT.changes.length} file (chỉ phần dùng chung; dữ liệu cá nhân đã bị .gitignore loại)` : 'Không có thay đổi mới')
    + (push ? `\nvà PUSH lên ${GIT.upstream || 'origin/' + GIT.branch}?` : '?');
  if (!confirm(ask)) return;
  $('gitgo').disabled = true; setMsg(push ? 'Đang commit và push…' : 'Đang commit…');
  try {
    const r = await fetch('/api/git', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message: $('gitmsg').value, push})});
    let k = {}; try { k = await r.json(); } catch (e) {}
    if (!r.ok || !k.ok) throw new Error(k.error || `HTTP ${r.status}`);
    setMsg((k.committed ? `✓ Commit ${k.sha}: ${k.message}` : 'Không có commit mới') + (k.pushed ? ' · ✓ đã push' : ''), 'ok');
    $('gitmsg').value = '';
  } catch (e) { setMsg('Chưa xong: ' + e.message, 'bad'); }
  gitLoad();
});
Saver.start(null, setMsg, 'khóa draft/paused: chọn ngày, lập lịch và khởi động ngay trên trang').then(ok => { if (ok && COURSES.length) poll(); if (HAS_GIT) gitLoad(); dataLoad(); });
"""


LANG_LABEL = {'vi': 'Tiếng Việt', 'ja': '日本語', 'en': 'English'}
TZ_CHOICES = ['Asia/Tokyo', 'Asia/Ho_Chi_Minh', 'Asia/Seoul', 'Asia/Singapore', 'Asia/Shanghai', 'Europe/London',
              'Europe/Berlin', 'America/New_York', 'America/Los_Angeles', 'UTC']


def profile_form(learner, has_profile):
    """Khung 👤 hồ sơ người học trên cổng: khởi tạo lần đầu (Bước 1) hoặc sửa; lưu qua POST /api/learner."""
    from courselib import PROFILE_SECTIONS, read_profile
    prof = read_profile()
    esc = html.escape
    langs = learner.get('languages', {})

    def sel(name, cur):
        return (f'<select name="{name}">' + ''.join(
            f'<option value="{c}"{" selected" if c == cur else ""}>{n}</option>' for c, n in LANG_LABEL.items()) + '</select>')

    def num(name, label, hint=''):
        return (f'<label>{label}<input type="number" name="{name}" min="0" max="600" step="5" '
                f'value="{esc(str(learner.get(name, "")))}">{f"<small>{hint}</small>" if hint else ""}</label>')
    fields = ''.join(
        f'<label><b>{esc(title)}</b> <small>— {esc(hint)}</small>'
        f'<textarea name="{key}" rows="3" maxlength="4000" placeholder="{esc(hint)}">{esc(prof.get(key, ""))}</textarea></label>'
        for key, title, hint in PROFILE_SECTIONS)
    form = (f'<form class="cset prof" id="prof" onsubmit="return false">{fields}'
            f'<div class="grid">'
            f'<label>Ngôn ngữ bài học{sel("lesson", langs.get("lesson", "vi"))}<small>note, giải thích đề</small></label>'
            f'<label>Ngôn ngữ đề quiz / mock{sel("quiz", langs.get("quiz", "en"))}<small>khác English → mock cuối trộn ~30% câu tiếng Anh</small></label>'
            f'<label>Ngôn ngữ flashcard{sel("flashcard", langs.get("flashcard", "vi"))}</label></div>'
            f'<div class="grid">{num("weekday_minutes", "Phút / ngày thường")}{num("weekend_minutes", "Phút / cuối tuần, ngày lễ")}'
            f'{num("weekday_cap", "Trần ngày thường", "replan được nới tới đây")}{num("weekend_cap", "Trần cuối tuần")}'
            f'<label>Giờ nhắc học<input type="time" name="reminder_time" value="{esc(str(learner.get("reminder_time", "21:00")))}"></label>'
            f'<label>Múi giờ<input name="timezone" list="tzs" value="{esc(str(learner.get("timezone", "Asia/Tokyo")))}">'
            f'<datalist id="tzs">' + ''.join(f'<option value="{t}">' for t in TZ_CHOICES) + '</datalist></label></div>'
            f'<div class="row"><button type="button" id="profsave">💾 Lưu hồ sơ</button>'
            f'<span class="muted">Lưu vào <code>learner.md</code> và <code>learner.json</code> trên máy bạn — không đưa lên GitHub. '
            f'Bài / thẻ / đề đã tạo giữ ngôn ngữ cũ.</span></div></form>')
    if not has_profile:
        return ('<section class="task onboard"><h2>👋 Bước 1 · Khởi tạo hồ sơ người học</h2>'
                '<p>Mô tả bản thân để bài giảng, ví dụ và lịch học hợp với bạn (viết tự nhiên, bỏ trống mục nào cũng được), '
                'chọn ngôn ngữ và quỹ thời gian. Cũng làm được trong Claude Code bằng <code>/hoso</code>.</p>'
                f'{form}</section>')
    return f'<h2>👤 Hồ sơ người học</h2><details class="task"><summary>Xem / sửa hồ sơ, ngôn ngữ, quỹ thời gian</summary>{form}</details>'


DATA_URL_HINT = 'https://github.com/&lt;tài-khoản&gt;/claude-code-cert-data.git'


def data_sections(has_profile):
    """(Bước 0 khôi phục — chỉ khi repo mới clone, khung ☁ sao lưu — khi đã có hồ sơ). Trạng thái thật nạp bằng GET /api/data."""
    connected = (ROOT / '.data-git').exists()
    step0 = '' if has_profile or connected else (
        '<section class="task onboard"><h2>⬇ Bước 0 · Đã có dữ liệu học trên repo private?</h2>'
        '<p>Đã học trên máy khác và sao lưu sang repo private (<code>scripts/data_sync.py</code>)? Nhập URL để tải hồ sơ, lịch, '
        'điểm, bài học về máy này — xong là học tiếp, không cần Bước 1. <b>Học lần đầu thì bỏ qua bước này.</b> '
        'Repo được kiểm tra trước: rỗng, hay có dữ liệu học hợp lệ; repo không phù hợp thì không thay đổi gì.</p>'
        '<form class="cset prof" onsubmit="return false"><label>URL repo dữ liệu private'
        f'<input id="dataurl0" placeholder="{DATA_URL_HINT}"></label>'
        '<div class="row"><button type="button" id="dataclone">⬇ Khôi phục dữ liệu</button>'
        '<span class="muted">Máy cần đăng nhập GitHub (<code>gh auth login</code> rồi <code>gh auth setup-git</code>).</span>'
        '</div></form></section>')
    cloud = '' if not has_profile else (
        '<h2>☁ Sao lưu dữ liệu</h2><section class="task" id="datasec"><div id="datainfo" class="muted">Đang kiểm tra kết nối…</div>'
        '<form class="cset prof" id="datainit" onsubmit="return false" hidden>'
        '<p class="muted">Tạo một repo <b>Private</b> trên GitHub (New repository → Private), ví dụ '
        '<code>claude-code-cert-data</code>, rồi dán URL vào đây — hoặc dán URL repo dữ liệu đã có từ máy khác. Repo được kiểm '
        'tra trước: rỗng → sao lưu lên; có dữ liệu học hợp lệ → kéo về và đồng bộ (file khác nhau giữ bản trên máy); '
        'không phù hợp, chưa có hoặc không truy cập được → không thay đổi gì.</p>'
        f'<label>URL repo dữ liệu private<input id="dataurl" placeholder="{DATA_URL_HINT}"></label>'
        '<div class="row"><button type="button" id="datainitgo">🔗 Kiểm tra &amp; kết nối</button></div></form>'
        '<div class="row" id="dataops" hidden><button type="button" id="datapush">⬆ Sao lưu</button>'
        '<button type="button" id="datapull">🔄 Đồng bộ</button> <button type="button" id="datare">↻</button></div></section>')
    return step0, cloud


def write_portal():
    from courselib import all_courses, is_maintainer, registry
    today = date.today().isoformat()
    learner = registry().get('learner', {})
    cards_html, today_rows, total = [], [], 0
    for c in all_courses():
        info = course_summary(c, today)
        cfg = c.cfg
        exam = cfg.get('exam_date', '')
        left = (date.fromisoformat(exam) - date.fromisoformat(today)).days if exam else None
        tentative = ' <span class="warn">(tạm đặt)</span>' if cfg.get('exam_date_tentative') else ''
        base = f'{c.id}/notes/html/'
        state = status_badge(info['status'])
        if info['backlog']:
            state += f' · nợ {len(info["backlog"])} buổi'
        tr = trend_of(info['scores'])
        if tr:
            state += f' · xu hướng {tr["arrow"]} {tr["label"]}'
        adherence = f'{round(100 * info["done"] / info["due"])}%' if info['due'] else '—'
        recent = ' · '.join(f'{s["id"]} <b>{s["score_pct"]}%</b>' for s in info['scores'][-3:]) or '<span class="muted">chưa có điểm</span>'
        weights = ' · '.join(f'{k} {v}%' for k, v in cfg.get('section_weights', {}).items())
        setup = ''
        if c.status in ('draft', 'paused'):
            prop = c.dir / 'plan' / 'schedule.proposed.csv'
            n_prop = len(read_csv('plan/schedule.proposed.csv')) if prop.exists() else 0
            n_plan = len(info['plan'])
            label = '✅ Áp dụng lịch &amp; khởi động' if n_prop else '🚀 Khởi động'
            off = '' if (n_prop or n_plan) else ' data-off="1" disabled title="Lập lịch trước"'
            setup = (f'<form class="setup" data-course="{c.id}"><b>⚙️ Cài đặt khóa ({html.escape(c.status)})</b>'
                     f'<div class="row"><label>Ngày bắt đầu <input type="date" name="start" value="{cfg.get("start_date", "")}" required></label>'
                     f'<label>Ngày thi <input type="date" name="exam" value="{exam}" required></label>'
                     f'<label class="ck"><input type="checkbox" name="tent"{" checked" if cfg.get("exam_date_tentative") else ""}> ngày thi tạm đặt</label></div>'
                     f'<div class="row"><button type="submit">💾 Lưu ngày</button>'
                     f'<button type="button" class="pjob" data-kind="plan">🗓 Lập lịch (Claude)</button>'
                     f'<button type="button" class="pjob" data-kind="activate"{off}>{label}</button></div>'
                     f'<div class="muted">Lịch hiện tại: {n_plan} buổi'
                     + (f' · lịch đề xuất: <b>{n_prop} buổi</b> (<a href="{c.id}/plan/schedule.proposed.csv">xem CSV</a>)' if n_prop else '')
                     + '</div></form>')
        if c.status == 'active':
            prop = c.dir / 'plan' / 'schedule.proposed.csv'
            n_prop = len(read_csv('plan/schedule.proposed.csv')) if prop.exists() else 0
            parts = []
            if cfg.get('exam_date_tentative'):
                parts.append(f'<div class="row"><b>📅 Ngày thi đang tạm đặt</b>'
                             f'<label>Ngày thi <input type="date" name="exam" value="{exam}" required></label>'
                             f'<button type="button" class="pjob" data-kind="examdate">✅ Chốt ngày thi</button></div>'
                             f'<div class="muted">Giữ ngày → chỉ bỏ “tạm đặt”. Đổi ngày → Claude lập lịch đề xuất, bạn xem rồi mới áp dụng.</div>')
            if n_prop:
                parts.append(f'<div class="row"><span>🗓 Lịch đề xuất: <b>{n_prop} buổi</b> '
                             f'(<a href="{c.id}/plan/schedule.proposed.csv">xem CSV</a>) · lịch hiện tại {len(info["plan"])} buổi</span>'
                             f'<button type="button" class="pjob" data-kind="applyplan">✅ Áp dụng lịch mới</button>'
                             f'<button type="button" class="pdis">✗ Bỏ đề xuất</button></div>')
            if parts:
                setup = f'<form class="cset" data-course="{c.id}">{"".join(parts)}</form>'
        missing = '' if info['built'] else '<div class="warn">Chưa xuất HTML: chạy <code>python scripts/export_notes_html.py --course ' + c.id + '</code></div>'
        cards_html.append(
            f'<div class="card course"><h2 style="margin-top:0;border:0"><a href="{base}index.html">{html.escape(cfg.get("exam_name", c.id))}</a></h2>'
            f'<div><span class="badge">{html.escape(c.id)}</span> <span class="badge">{html.escape(c.status)}</span> '
            f'· thi <b>{exam}</b>{tentative}{f" · còn {left} ngày" if left is not None and left >= 0 else ""}</div>'
            f'<div>Trạng thái: {state} · bám kế hoạch {adherence} ({info["done"]}/{info["due"]} buổi)</div>'
            f'<div>Điểm gần nhất: {recent}</div>'
            f'<div class="muted">{html.escape(weights)}</div>{missing}{setup}'
            f'<div class="links"><a href="{base}results.html">📊 Kết quả &amp; trạng thái</a><a href="{base}index.html">📅 Lịch học</a>'
            f'<a href="{base}index.html#topics">📚 Chủ đề ({info["noted"]}/{len(TOPICS)} đã soạn)</a>'
            f'<a href="{base}exams.html">📝 Đề thi ({info["exams"]})</a>'
            f'<a href="{base}flashcards.html">🃏 Flashcards ({info["cards"]})</a>'
            f'<a href="{base}topics/exam-guide.html">📘 Exam Guide</a></div></div>')
        r = info['today_row']
        if r and r['type'] not in ('rest',) and c.status == 'active':
            mins = int(r['minutes'] or 0)
            total += mins if r['type'] != 'exam' else 0
            st = (f'<span class="ok">✅ {info["today_entry"]["status"]}</span>' if info['today_entry']
                  else '<span class="warn">chưa check-in</span>')
            today_rows.append(f'<tr><td><b>{html.escape(c.short)}</b></td><td>{tx(r["title"], load_schedule_tr(c.dir, c.languages))}</td>'
                              f'<td>{mins}′</td><td>{st}</td><td>'
                              + ('' if info['today_entry'] else today_ck(c, base, r, today))
                              + '</td></tr>')
    wd = date.today().weekday()
    budget = learner.get('weekend_minutes', 90) if wd >= 5 else learner.get('weekday_minutes', 45)
    cap = learner.get('weekend_cap', 135) if wd >= 5 else learner.get('weekday_cap', 75)
    for rule in learner.get('constraints', []):
        if rule['from'] <= today <= rule['to']:
            budget = cap = rule['max_minutes']
    over = (f' <span class="bad">⚠ vượt trần {cap} phút</span>' if total > cap
            else f' / quỹ {budget} phút' + (f' <span class="muted">(trong trần {cap})</span>' if total > budget else ''))
    today_html = (f'<h2>Hôm nay {today}</h2><table><thead><tr><th>Khóa</th><th>Nội dung</th><th>Phút</th>'
                  f'<th>Check-in</th><th></th></tr></thead><tbody>{"".join(today_rows)}</tbody></table>'
                  f'<p>Tổng: <b>{total} phút</b>{over}</p>') if today_rows else f'<h2>Hôm nay {today}</h2><p class="muted">Không có lịch học.</p>'
    css = CSS + RESULT_CSS + ('.course .links{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:8px}.cards.wide{grid-template-columns:repeat(auto-fill,minmax(420px,1fr))}'
                              ':is(form.setup,form.cset){border-top:1px dashed var(--line);margin-top:10px;padding-top:8px}'
                              ':is(form.setup,form.cset) .row{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:end;margin:6px 0}'
                              ':is(form.setup,form.cset) label{font-size:14px}:is(form.setup,form.cset) input[type=date]{font:inherit;display:block;padding:3px 6px;'
                              'border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg)}'
                              ':is(form.setup,form.cset) button{font:inherit;font-size:14px;padding:4px 12px;border-radius:6px;border:1px solid var(--accent);'
                              'background:var(--soft);color:var(--fg);cursor:pointer}:is(form.setup,form.cset) button:disabled{opacity:.6;cursor:default;border-color:var(--line)}'
                              '#out{white-space:pre-wrap}'
                              'form.prof textarea,form.prof select,form.prof input:not([type=checkbox]){font:inherit;font-size:14px;display:block;width:100%;'
                              'box-sizing:border-box;padding:4px 6px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg)}'
                              'form.prof .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px 14px;margin:6px 0}'
                              'form.prof label{display:block;margin:8px 0}form.prof small{color:var(--muted)}'
                              'section.onboard{border:2px solid var(--accent)}')
    has_profile = PROFILE_MD.exists()
    prof = profile_form(learner, has_profile)
    step0, cloud = data_sections(has_profile)
    body = (f'<h1>🎓 Các khóa ôn thi chứng chỉ Claude</h1>'
            f'<p class="muted">Cập nhật {today}'
            f'<button type="button" id="refresh" title="Xuất lại HTML của cổng và mọi khóa đang học">🔄 Cập nhật trang</button></p>'
            f'<div id="msg" class="muted"></div><section id="out" class="task" hidden><h2 id="outt"></h2><div id="outb"></div></section>'
            + step0 + ('' if has_profile else prof) +
            f'{today_html}<h2>Khóa học</h2>'
            + ('' if has_profile else '<p class="muted"><b>Bước 2 · chọn khóa:</b> ở thẻ khóa muốn học, chọn ngày bắt đầu và ngày thi → '
               '💾 Lưu ngày → 🗓 Lập lịch → xem lịch đề xuất → ✅ Áp dụng lịch &amp; khởi động.</p>')
            + (f'<div class="cards wide">{"".join(cards_html)}</div>' if cards_html else
               '<p class="muted">Chưa có khóa học nào. Trong Claude Code gõ <code>/khoa them &lt;id&gt;</code> để thêm khóa đầu tiên.</p>')
            + (prof if has_profile else '') + cloud
            + ('' if not is_maintainer() else
              '<h2>🔁 Đồng bộ GitHub <span class="muted" style="font-size:.7em">· chỉ maintainer</span></h2>'
              '<section class="task"><p class="muted">Commit phần <b>dùng chung</b> của repo '
              '(script, skill, <code>CLAUDE.md</code>, khóa học, Exam Guide, note Skilljar). Lịch, điểm, đề, bài học, flashcard, '
              '<code>learner.*</code> bị <code>.gitignore</code> loại và còn được <code>scripts/git_sync.py</code> chặn thêm lần nữa.</p>'
              '<div id="gitinfo" class="muted">Đang đọc trạng thái git…</div>'
              '<details><summary>File thay đổi</summary><ul id="gitlist"></ul></details>'
              '<form class="cset" onsubmit="return false"><div class="row">'
              '<label style="flex:1;min-width:260px">Nội dung commit (để trống = tự tạo)'
              '<input id="gitmsg" type="text" maxlength="500" style="display:block;width:100%;font:inherit;padding:3px 6px;'
              'border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg)"></label>'
              '<label class="ck"><input type="checkbox" id="gitpush"> push lên GitHub</label>'
              '<button type="button" id="gitgo" disabled>💾 Commit</button> <button type="button" id="gitre">↻</button>'
              '</div></form></section>'))
    out = ROOT / 'courses' / 'index.html'
    out.write_text(f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
                   f'<meta name="viewport" content="width=device-width,initial-scale=1">'
                   f'<title>Các khóa ôn thi Claude</title><style>{css}</style></head><body>'
                   f'<main>{body}</main><script>{SAVER_JS}{PORTAL_JS}{REFRESH_JS}</script></body></html>', encoding='utf-8')
    print(f'Cổng tổng hợp → {out.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
