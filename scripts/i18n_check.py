"""Kiểm tra từ điển giao diện scripts/i18n_ui.json (nút 🌐 đổi ngôn ngữ giao diện) — dành cho maintainer.

    python scripts/i18n_check.py            # chuỗi tiếng Việt trong script chưa có trong từ điển
    python scripts/i18n_check.py --pages    # + chữ tiếng Việt còn sót trên các trang đã xuất (courses/**/notes/html), theo ja
    python scripts/i18n_check.py --stub     # thêm các khóa thiếu vào từ điển với bản dịch rỗng (dịch tay sau)

Thêm / sửa chuỗi giao diện trong export_notes_html.py, notes_server.py... thì thêm bản dịch ja / en vào i18n_ui.json
(khóa = chuỗi tiếng Việt, {0} {1} = phần thay đổi). Vùng nội dung (bài học, đề, thẻ) đánh dấu data-noi18n, không dịch.
"""
import argparse
import io
import json
import re
import sys
import tokenize
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DICT = ROOT / 'scripts' / 'i18n_ui.json'
LANG = 'ja'
keys = {}
BAD = ['=>', "$('", 'setMsg', '//', r'\s', r'\d', '(?:', '(?=', '(?m)', '|', '{ ', ' }', 'python scripts', 'ccd-coach', 'ccd-tutor',
       'ccd-examiner', 'Trả lời:', 'KHÔNG', 'Người học đã bấm', 'Yêu cầu gửi từ trang web', 'schedule.proposed.csv có',
       'Gọi agent', '`', '[1-9]', 'Người học check-in', 'Người học chốt', 'Người học đã xem', 'Không replan',
       'Bổ sung flashcard cho bài học buổi', 'Soạn bài cho buổi']


VI = re.compile(r'[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđĐÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚĂƯƠ]')
FILES = ['export_notes_html.py', 'notes_server.py', 'courselib.py', 'skilljar_index.py', 'selfcheck.py', 'exam_web.py',
         'data_sync.py', 'git_sync.py']
SKIP_JS = {'I18N_JS'}


def add(text, src):
    text = re.sub(r'\s+', ' ', text).strip()
    if not text or not VI.search(text):
        return
    pieces = [text]
    for sep in (' · ', ' — '):
        pieces = [x for p in pieces for x in ([p] + [y.strip() for y in p.split(sep)] if sep in p else [p])]
    for p in pieces:
        p = p.strip(' ·—:;,.')
        p = re.sub(r'^(\{\d+\}\s*)+$', '', p)
        ph = re.findall(r'\{\d+\}', p)
        if p and VI.search(p) and len(p) < 400 and len(ph) == len(set(ph)):
            keys.setdefault(p, src)
            # {n} ở đầu / cuối thường là HTML chèn vào → nút chữ thật trên trang không có phần đó
            bare = re.sub(r'^(\{\d+\}\s*)+|(\s*\{\d+\})+$', '', p).strip(' ·—:;,.')
            if bare != p and VI.search(bare) and not bare.startswith(('/', '(', '{')) and not any(x in bare for x in BAD):
                keys.setdefault(bare, src)


def segments(s):
    """Tách theo thẻ HTML / entity → các đoạn chữ (+ giá trị title / placeholder / aria-label trong thẻ)."""
    s = s.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('\\n', '\n')
    attrs = re.findall(r'(?:title|placeholder|aria-label)=\\?"([^"\\]+)\\?"', s)
    return attrs + [x for x in re.split(r'<[^>]*>|\n', s)]


def placeholders(s, kind):
    n = [0]

    def rep(_):
        n[0] += 1
        return '{%d}' % (n[0] - 1)
    if kind == 'f':
        s = re.sub(r'\{\{|\}\}', lambda m: m.group(0)[0], s)
        s = re.sub(r'(?<!\{)\{[^{}]+\}(?!\})', rep, s)
    elif kind == 'js':
        s = re.sub(r'\$\{[^{}]*(\{[^{}]*\}[^{}]*)*\}', rep, s)
    return s


def literal_value(tok):
    s = tok.string
    m = re.match(r'([rRbBuUfF]*)("""|\'\'\'|"|\')', s)
    prefix, q = m.group(1).lower(), m.group(2)
    body = s[len(m.group(1)) + len(q):-len(q)]
    return body, 'f' in prefix


def source_keys():
    for name in FILES:
        path = ROOT / 'scripts' / name
        src = path.read_text(encoding='utf-8')
        # JS nhúng trong hằng *_JS = r"""..."""
        for m in re.finditer(r'^(\w+_JS) = r?"""(.*?)"""', src, re.S | re.M):
            if m.group(1) in SKIP_JS:
                continue
            js = m.group(2)
            for lm in re.finditer(r"`((?:[^`\\]|\\.)*)`|'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"", js):
                body = lm.group(1) if lm.group(1) is not None else (lm.group(2) if lm.group(2) is not None else lm.group(3))
                body = placeholders(body, 'js') if lm.group(1) is not None else body
                for seg in segments(body):
                    add(seg, f'{name}:{m.group(1)}')
        js_spans = [(m.start(), m.end()) for m in re.finditer(r'^\w+_JS = r?""".*?"""', src, re.S | re.M)]
        lines = src.splitlines(keepends=True)
        offs = [0]
        for ln in lines:
            offs.append(offs[-1] + len(ln))
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
        k = 0
        while k < len(toks):
            t = toks[k]
            if t.type != tokenize.STRING:
                k += 1
                continue
            pos = offs[t.start[0] - 1] + t.start[1]
            if any(a <= pos < b for a, b in js_spans):
                k += 1
                continue
            # gộp chuỗi viết liền (nối ngầm)
            group = [t]
            j = k + 1
            while j < len(toks) and toks[j].type in (tokenize.STRING, tokenize.NL, tokenize.COMMENT):
                if toks[j].type == tokenize.STRING:
                    group.append(toks[j])
                j += 1
            prev = next((x for x in reversed(toks[:k]) if x.type not in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT)), None)
            nxt = toks[j] if j < len(toks) else None
            is_doc = (prev is None or prev.type == tokenize.NEWLINE or (prev.type == tokenize.OP and prev.string == ':')) and \
                     nxt is not None and nxt.type == tokenize.NEWLINE and group[0].string.lstrip('rRbBuUfF').startswith(('"""', "'''"))
            line_text = lines[t.start[0] - 1]
            if not is_doc and not re.search(r'\bprint\(|\blog\(|argparse|help=|add_argument', line_text):
                body = ''
                for g in group:
                    b, is_f = literal_value(g)
                    if is_f:   # chuỗi lồng trong biểu thức {...} của f-string, vd {"" if x else "Chưa có đề nào."}
                        for expr in re.findall(r'(?<!\{)\{([^{}]+)\}', b):
                            for lit in re.findall(r'"([^"]*)"|\'([^\']*)\'', expr):
                                for seg in segments(lit[0] or lit[1]):
                                    add(seg, name)
                    body += placeholders(b, 'f') if is_f else b
                for seg in segments(body):
                    add(seg, name)
            k = j
    out = set()
    for x in keys:
        if '="' in x:
            out.update(v.strip() for v in re.findall(r'(?:title|placeholder|aria-label)="([^"]+)"', x) if VI.search(v))
        elif not any(b in x for b in BAD) and not re.search(r'\w\(.*\);|;\s*$|(const|let|var)\s', x) and not x.startswith(('#', '.', '*', '-', '>', 'const ', 'let ', 'if (', 'return ')) \
                and len(x) <= 220:
            out.add(x)
    return sorted(out)


D = {k: v for k, v in json.loads(DICT.read_text(encoding='utf-8')).items() if not k.startswith('_')} if DICT.exists() else {}
exact, pats = {}, []
for k, v in D.items():
    if not re.search(r'\{\d+\}', k):
        exact[k] = v
        continue
    names, parts = [], []
    for p in re.split(r'(\{\d+\})', k):
        m = re.fullmatch(r'\{(\d+)\}', p)
        if m:
            names.append(m.group(1))
            parts.append(r'([^·—]+?)')
        else:
            parts.append(re.escape(p))
    pats.append((re.compile('^' + ''.join(parts) + '$'), names, v, len(re.sub(r'\{\d+\}', '', k))))
pats.sort(key=lambda x: -x[3])


def tr(s):
    m = re.match(r'^(\s*)([\s\S]*?)(\s*)$', s)
    core = m.group(2)
    if not core or not re.search(r'[A-Za-zÀ-ỹ]', core):
        return s
    out = exact.get(core, {}).get(LANG)
    if not out:
        for rx, names, v, _ in pats:
            r = rx.match(core)
            if r and v.get(LANG):
                out = re.sub(r'\{(\d+)\}', lambda x: tr(r.group(names.index(x.group(1)) + 1)) if x.group(1) in names else '', v[LANG])
                break
    if not out:
        q = re.match(r'^([·—:;,.\s]*)([\s\S]*?)([·—:;,.…\s]*)$', core)
        if q.group(2) and q.group(2) != core and tr(q.group(2)) != q.group(2):
            out = q.group(1) + tr(q.group(2)) + q.group(3)
    if not out:
        q = re.match(r'^([\d.,/%]+)\s+([\s\S]+)$', core)
        if q and tr(q.group(2)) != q.group(2):
            out = q.group(1) + ' ' + tr(q.group(2))
    if not out:
        for sep in (' · ', ' — '):
            if sep in core:
                parts = core.split(sep)
                done = [tr(x) for x in parts]
                if done != parts:
                    out = sep.join(done)
                    break
    return m.group(1) + out + m.group(3) if out else s


class P(HTMLParser):
    SKIPTAGS = {'script', 'style', 'textarea', 'code', 'pre', 'kbd'}

    def __init__(self):
        super().__init__()
        self.stack, self.miss = [], []

    def state(self):
        for tag, flag in reversed(self.stack):
            if flag:
                return flag
        return 'tr'

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        flag = 'skip' if tag in self.SKIPTAGS or 'data-noi18n' in a else ('tr' if 'data-i18n' in a else None)
        if tag not in ('br', 'img', 'input', 'meta', 'link', 'hr', 'source', 'wbr'):
            self.stack.append((tag, flag))
        if self.state() == 'tr':
            for k in ('title', 'placeholder', 'aria-label'):
                if a.get(k) and VI.search(a[k]) and tr(a[k]) == a[k]:
                    self.miss.append(a[k].strip())

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.state() == 'tr' and VI.search(data) and tr(data) == data:
            self.miss.append(re.sub(r'\s+', ' ', data).strip())




def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--pages', action='store_true')
    ap.add_argument('--stub', action='store_true')
    a = ap.parse_args()
    missing = [k for k in source_keys() if k not in D or not D[k].get('ja') or not D[k].get('en')]
    print(f'Từ điển: {len(D)} khóa · thiếu / chưa dịch: {len(missing)}')
    for k in missing:
        print('  ', k)
    if a.stub and missing:
        full = json.loads(DICT.read_text(encoding='utf-8')) if DICT.exists() else {}
        for k in missing:
            full.setdefault(k, {'ja': '', 'en': ''})
        DICT.write_text(json.dumps(full, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'Đã thêm {len(missing)} khóa rỗng vào {DICT.relative_to(ROOT)}')
    if a.pages:
        miss = Counter()
        for p in [ROOT / 'courses' / 'index.html'] + sorted((ROOT / 'courses').glob('*/notes/html/**/*.html')):
            if p.exists():
                h = P()
                h.feed(p.read_text(encoding='utf-8'))
                miss.update(h.miss)
        print(f'Trang đã xuất: {len(miss)} chuỗi tiếng Việt chưa dịch ({LANG})')
        for x, n in miss.most_common():
            print(f'{n:5}  {x}')
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
