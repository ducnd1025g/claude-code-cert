"""Danh sách course Skilljar (prep course) của từng khóa, lấy từ .claude/skills/skilljar/paths.json.

Hai đầu ra:
  1. Mục "Tài liệu Skilljar" trong courses/<id>/COURSE.md (file dùng chung, lên git): CHỈ danh mục
     (tên EN / JA, link), không có trạng thái đọc. Nằm giữa <!-- skilljar:start --> / <!-- skilljar:end -->;
     chưa có thì thêm vào cuối file.
  2. Trang web courses/<id>/notes/html/skilljar.html: danh mục + đã đọc hay chưa (có file note = đã đọc,
     ngày đọc lấy ở đầu note) + link tới note. Trang này do export_notes_html.py gọi skilljar_body().

    python scripts/skilljar_index.py            # cập nhật COURSE.md của mọi khóa có path trong paths.json
    python scripts/skilljar_index.py ccar-f     # một khóa
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATHS = ROOT / '.claude' / 'skills' / 'skilljar' / 'paths.json'
START, END = '<!-- skilljar:start -->', '<!-- skilljar:end -->'


def load():
    data = json.loads(PATHS.read_text(encoding='utf-8'))
    base = data.get('base', '').rstrip('/')
    by_course = {}
    for e in data['paths']:
        by_course.setdefault(e['course'], []).append(e)
    return base, by_course


def en_title(c):
    t = c.get('title_en') or (c.get('alt_en') or {}).get('title') or ''
    return t + (' (suy ra)' if t and 'slug' in (c.get('title_en_source') or '') else '')


def course_links(c, base):
    links = [('JA', f"{base}/{c['slug']}")]
    if c.get('slug_en'):
        links.append(('EN', f"{base}/{c['slug_en']}"))
    elif (c.get('alt_en') or {}).get('url'):
        links.append(('EN', base + c['alt_en']['url']))
    return links


def notes_of(c):
    """[(nhãn, tên file note)] — course chia phần thì mỗi phần một note."""
    if c.get('parts'):
        return [(f"Phần {p['part']} · bài {p['lessons'].split(' ')[0]}", p['note']) for p in c['parts']]
    return [('', c['note'])] if c.get('note') else []


def size_of(c):
    if c.get('screens'):
        return f"{c['screens']} màn"
    if c.get('lessons'):
        return f"{c['lessons']} bài"
    return ''


# ---------- 1. COURSE.md (chỉ danh mục) ----------
def cell(s):
    return str(s or '').replace('|', '\\|').replace('\n', ' ')


def render_md(entries, base):
    out = [START, '', '## Tài liệu Skilljar (prep course)', '',
           '> Sinh tự động từ `.claude/skills/skilljar/paths.json` bằng `python scripts/skilljar_index.py`, đừng sửa tay. '
           'Trạng thái đã đọc và link note xem ở trang web của khóa (`notes/html/skilljar.html`). '
           'Tên EN ghi "(suy ra)" là đặt theo slug URL, chưa đối chiếu tiêu đề chính thức.', '']
    for e in entries:
        out.append(f"**Path `{e['key']}`:** [{cell(e.get('title'))}]({base}{e['path']})"
                   + (f" · bản EN: <{base}{e['path_en']}>" if e.get('path_en') else ''))
        out += ['', '| # | Tên tiếng Anh | Tên tiếng Nhật | Link | Quy mô |', '|---|---|---|---|---|']
        for c in e.get('courses', []):
            links = ' · '.join(f'[{k}]({u})' for k, u in course_links(c, base))
            out.append(f"| {c['no']} | {cell(en_title(c))} | {cell(c.get('title_ja'))} | {links} | {size_of(c)} |")
        out.append('')
    out.append(END)
    return '\n'.join(out)


def update_course_md(cid, entries, base):
    f = ROOT / 'courses' / cid / 'COURSE.md'
    if not f.exists():
        print(f'  bỏ qua {cid}: không có COURSE.md')
        return
    raw = f.read_bytes().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    text = raw.replace('\r\n', '\n')
    block = render_md(entries, base)
    if START in text and END in text:
        text = re.sub(re.escape(START) + r'.*?' + re.escape(END), lambda m: block, text, flags=re.S)
    else:
        text = text.rstrip('\n') + '\n\n' + block + '\n'
    f.write_bytes(text.replace('\n', nl).encode('utf-8'))
    print(f"  {cid}: {sum(len(e.get('courses', [])) for e in entries)} course → {f.relative_to(ROOT)}")


# ---------- 2. Trang web (danh mục + trạng thái đọc) ----------
def read_date(note_path):
    try:
        head = note_path.read_text(encoding='utf-8-sig')[:3000]
    except OSError:
        return ''
    m = re.search(r'(?:Đọc|đọc)[^\n]{0,40}?(\d{4}-\d{2}-\d{2})', head) or re.search(r'(\d{4}-\d{2}-\d{2})', head)
    return m.group(1) if m else ''


def skilljar_body(cid, notes_dir, topic_href='topics/'):
    """HTML phần thân trang skilljar.html của một khóa; '' nếu khóa không có path Skilljar."""
    base, by_course = load()
    entries = by_course.get(cid)
    if not entries:
        return ''
    esc = html.escape
    total = done = 0
    parts = []
    for e in entries:
        rows = []
        for c in e.get('courses', []):
            notes = notes_of(c)
            cells = []
            for label, n in notes:
                total += 1
                p = notes_dir / n
                if p.exists():
                    done += 1
                    d = read_date(p)
                    cells.append(f'{esc(label) + ": " if label else ""}<a href="{topic_href}{esc(Path(n).stem)}.html">✅ đã đọc</a>'
                                 + (f' <small>{esc(d)}</small>' if d else ''))
                else:
                    cells.append(f'{esc(label) + ": " if label else ""}<span class="muted">chưa đọc</span>')
            if not notes:
                total += 1
                cells.append('<span class="muted">chưa đọc</span>')
            links = ' · '.join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{k}</a>' for k, u in course_links(c, base))
            gap = f'<br><small class="muted">Thiếu: {esc(c["gaps"])}</small>' if c.get('gaps') and any(
                (notes_dir / n).exists() for _, n in notes) else ''
            rows.append(f'<tr><td>{c["no"]}</td><td>{esc(en_title(c))}</td><td>{esc(c.get("title_ja") or "")}</td>'
                        f'<td>{links}</td><td>{esc(size_of(c))}</td><td>{"<br>".join(cells)}{gap}</td></tr>')
        en = (f' · <a href="{esc(base + e["path_en"])}" target="_blank" rel="noopener">bản EN</a>'
              if e.get('path_en') else '')
        parts.append(f'<h2>Path <code>{esc(e["key"])}</code>: <a href="{esc(base + e["path"])}" target="_blank" '
                     f'rel="noopener">{esc(e.get("title") or "")}</a>{en}</h2>'
                     '<table><thead><tr><th>#</th><th>Tên tiếng Anh</th><th>Tên tiếng Nhật</th><th>Link</th>'
                     '<th>Quy mô</th><th>Note</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')
    head = (f'<h1>🎓 Tài liệu Skilljar</h1><p>Đã đọc <b>{done}/{total}</b> note. Có file note trong '
            f'<code>notes/</code> nghĩa là đã đọc; đọc tiếp bằng <code>/skilljar doc &lt;path&gt; tiep</code>. '
            'Link JA/EN mở trang course trên Skilljar (cần đăng nhập tài khoản partner). '
            'Tên EN ghi "(suy ra)" là đặt theo slug URL.</p>')
    return head + ''.join(parts)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    base, by_course = load()
    only = sys.argv[1:]
    for cid, entries in by_course.items():
        if not only or cid in only:
            update_course_md(cid, entries, base)


if __name__ == '__main__':
    main()
