"""Dùng chung cho export_notes_html.py (trang tự đánh giá / câu mẫu) và notes_server.py (ghi file).

- parse_samples(course)            câu mẫu Exam Guide mục 7: đề, lựa chọn, đáp án, giải thích
- apply_self_assessment(course, d) ghi điểm 1–5 + ghi chú vào notes/self-assessment.md
- apply_samples(course, done)      chấm lại câu mẫu, ghi mục "Câu mẫu" của self-assessment.md + câu sai vào traps.md
"""
from __future__ import annotations

import re
import shutil

SA_HEAD = re.compile(r'\|\s*Domain\s*\|\s*Skill\s*\|')


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip('|').split('|')]


def clean(text) -> str:
    return re.sub(r'\s+', ' ', str(text).replace('|', '/')).strip()


def read_text(path):
    raw = path.read_bytes()
    return raw.decode('utf-8-sig'), raw.startswith(b'\xef\xbb\xbf'), (b'\r\n' in raw)


def write_text(path, lines, bom, crlf, backup=False):
    if backup and path.exists():
        shutil.copy2(path, path.with_suffix(path.suffix + '.bak'))
    nl = '\r\n' if crlf else '\n'
    path.write_bytes((b'\xef\xbb\xbf' if bom else b'') + (nl.join(lines).rstrip() + nl).encode('utf-8'))


# ---------- câu mẫu mục 7 ----------

def parse_samples(course) -> list[dict]:
    path = course.dir / 'exam-guide.md'
    if not path.exists():
        return []
    text = path.read_text(encoding='utf-8-sig')
    m = re.search(r'(?ms)^## 7\..*?(?=^## \d|\Z)', text)
    if not m:
        return []
    sec = m.group(0)
    key_part = ''
    if '<details' in sec:
        sec, key_part = sec.split('<details', 1)
    codes = {v.get('no'): k for k, v in course.cfg.get('sections', {}).items()}

    keys = {}
    for k in re.finditer(r'(?m)^(?:- )?\*\*Sample\s*(\d+)\s*:\s*([A-E](?:\s*,\s*[A-E])*)\.?\*\*\s*(.+)$', key_part):
        keys[int(k.group(1))] = (re.sub(r'\s', '', k.group(2)).split(','), k.group(3).strip())

    out = []
    for block in re.split(r'(?m)^(?=\*\*Sample\s*\d+)', sec)[1:]:
        h = re.match(r'\*\*(Sample\s*(\d+)[^*]*)\*\*\s*(.*)', block, re.S)
        if not h:
            continue
        n = int(h.group(2))
        header = h.group(1).strip().rstrip('.')
        q_lines, options = [], []
        for line in h.group(3).splitlines():
            o = re.match(r'\s*-\s*([A-E])\.\s*(.+)', line)
            if o:
                options.append([o.group(1), o.group(2).strip()])
            elif options and line.strip() and not line.startswith(' '):
                break
            elif not options:
                q_lines.append(line)
        d = re.search(r'Domain\s*(\d+)', header)
        dom_no = int(d.group(1)) if d else None
        answer, rationale = keys.get(n, ([], ''))
        out.append({'n': n, 'header': header, 'domain_no': dom_no, 'code': codes.get(dom_no, ''),
                    'question': '\n'.join(q_lines).strip(), 'options': options,
                    'answer': answer, 'rationale': rationale})
    return out


# ---------- tự đánh giá ----------

def apply_self_assessment(course, data: dict) -> dict:
    """data: {scores: {"12/01": {skill: "1".."5" | ""}}, notes: {skill: text}} → ghi vào bảng của self-assessment.md."""
    md = course.dir / 'notes' / 'self-assessment.md'
    text, bom, crlf = read_text(md)
    lines = text.splitlines()
    head = next((i for i, l in enumerate(lines) if SA_HEAD.match(l)), None)
    if head is None:
        raise ValueError(f'Không thấy bảng "| Domain | Skill | ..." trong {md.name}')
    cols = cells(lines[head])
    rounds = cols[2:-1]
    scores, notes = data.get('scores', {}) or {}, data.get('notes', {}) or {}
    changed, total, filled = 0, 0, {r: 0 for r in rounds}
    for i in range(head + 2, len(lines)):
        if not lines[i].startswith('|'):
            break
        total += 1
        c = cells(lines[i])
        c += [''] * (len(cols) - len(c))
        skill, before = c[1], list(c)
        for k, r in enumerate(rounds):
            v = str((scores.get(r) or {}).get(skill, c[2 + k])).strip()
            if v and not re.fullmatch(r'[1-5]', v):
                raise ValueError(f'Điểm không hợp lệ "{v}" cho "{skill}" ({r}); chỉ nhận 1–5 hoặc để trống')
            c[2 + k] = v
            filled[r] += bool(v)
        if skill in notes:
            c[-1] = clean(notes[skill])
        if c != before:
            changed += 1
            lines[i] = '| ' + ' | '.join(c) + ' |'
    if changed:
        write_text(md, lines, bom, crlf, backup=False)
    return {'changed': changed, 'total': total, 'filled': filled, 'file': md.name}


# ---------- câu mẫu: ghi kết quả ----------

SAMPLE_SECTION = '## Câu mẫu Exam Guide mục 7'


def first_sentence(text: str, limit=220) -> str:
    m = re.match(r'(.+?[.。])(\s|$)', text)
    s = m.group(1) if m else text
    return s if len(s) <= limit else s[:limit - 1] + '…'


def mmss(sec) -> str:
    sec = int(sec or 0)
    return f'{sec // 60} phút {sec % 60:02d} giây'


def apply_samples(course, done: dict) -> dict:
    """done = {date, seconds, results: [{n, choice: [..]}]} (từ samples.html) → chấm lại theo exam-guide và ghi:
    notes/self-assessment.md mục "Câu mẫu Exam Guide mục 7" + notes/traps.md (câu sai)."""
    day = str(done.get('date') or '')[:10]
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
        raise ValueError(f'Ngày không hợp lệ: {day!r}')
    samples = {s['n']: s for s in parse_samples(course)}
    results = []
    for r in done.get('results', []):
        s = samples.get(int(r.get('n', 0)))
        if not s:
            continue
        choice = sorted(set(c for c in r.get('choice', []) if re.fullmatch(r'[A-E]', str(c))))
        results.append({'s': s, 'choice': choice, 'ok': bool(choice) and choice == sorted(s['answer']),
                        'guess': bool(r.get('guess'))})
    if not results:
        raise ValueError('Không có câu trả lời hợp lệ')
    correct = sum(r['ok'] for r in results)

    md = course.dir / 'notes' / 'self-assessment.md'
    text, bom, crlf = read_text(md)
    lines = text.splitlines()
    rows = [f"| {day} | Sample {r['s']['n']} | {r['s']['code']} | {','.join(r['choice']) or '—'} | "
            f"{','.join(r['s']['answer'])} | {'✅' if r['ok'] else '❌'} | {'?' if r['guess'] else ''} |" for r in results]
    summary = f'- {day}: {correct}/{len(results)} đúng · {mmss(done.get("seconds"))}'
    idx = next((i for i, l in enumerate(lines) if l.strip() == SAMPLE_SECTION), None)
    if idx is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ['', SAMPLE_SECTION, '', 'Làm trên trang `notes/html/samples.html`; mỗi lần nộp thêm dòng mới.', '',
                  '| Ngày | Câu | Domain | Chọn | Đáp án | Kết quả | Đoán |', '|---|---|---|---|---|---|---|',
                  *rows, '', summary]
    else:
        end = next((i for i in range(idx + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
        tbl = [i for i in range(idx, end) if lines[i].startswith('|')]
        at = (tbl[-1] + 1) if tbl else end
        lines[at:at] = rows
        end += len(rows)
        while end > 0 and not lines[end - 1].strip():
            end -= 1
        lines[end:end] = [summary]
    write_text(md, lines, bom, crlf, backup=False)

    traps = 0
    tp = course.dir / 'notes' / 'traps.md'
    if tp.exists() and any(not r['ok'] for r in results):
        t_text, t_bom, t_crlf = read_text(tp)
        t_lines = t_text.splitlines()
        new = []
        for r in results:
            if r['ok']:
                continue
            s, tag = r['s'], f"Exam Guide mục 7 · Sample {r['s']['n']}"
            if any(day in l and tag in l for l in t_lines):
                continue
            picked = '; '.join(f'{c}. {t}' for c, t in s['options'] if c in r['choice']) or 'bỏ trống'
            picked = picked if len(picked) <= 140 else picked[:139] + '…'
            new.append(f"| {day} | {tag} ({s['code']}) | Chọn {clean(picked)} | "
                       f"Đáp án {','.join(s['answer'])}: {clean(first_sentence(s['rationale'].replace('`', '')))} |")
        if new:
            tbl = [i for i, l in enumerate(t_lines) if l.startswith('|')]
            at = (tbl[-1] + 1) if tbl else len(t_lines)
            t_lines[at:at] = new
            write_text(tp, t_lines, t_bom, t_crlf, backup=False)
            traps = len(new)
    return {'correct': correct, 'total': len(results), 'traps': traps, 'date': day}
