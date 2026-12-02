"""Làm đề trên web và kiểm soát lặp câu giữa các đề của một khóa.

    python scripts/exam_web.py overlap --course f <id-đề>     # tỉ lệ câu lặp so với các đề cũ; exit 1 nếu > 30%
    python scripts/exam_web.py grade --course f <id-đề> "1A 2C 3BD 7B?" [--seconds 1500] [--retake]

Dùng bởi:
- export_notes_html.py: parse_exam() dựng trang làm bài exams/<id>.html (chỉ từ <id>.md, không có đáp án);
- notes_server.py: grade() chấm khi người học bấm Nộp bài trên web.

grade() là bộ chấm tất định, đọc <id>.key.md **chỉ sau khi người học đã nộp**, ghi giống ccd-grader:
<id>.result.md (lần làm lại: .result-2.md, ...), progress/scores.csv, progress/topic-stats.csv (không cộng khi retake).
Không bao giờ in nội dung key ra stdout trước khi chấm.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from courselib import resolve  # noqa: E402

MAX_REPEAT = 0.30          # tỉ lệ câu lặp tối đa (không tính câu đang sai)
SIMILAR = 0.80             # ngưỡng coi hai câu là một
MULTI_WORDS = {'two': 2, 'three': 3, 'hai': 2, 'ba': 3, '二': 2, '三': 3, '２': 2, '３': 3}


# ---------- đọc đề ----------

def find_exam(course, exam_id):
    hits = sorted((course.dir / 'exams').glob(f'*/{exam_id}.md'))
    if not hits:
        raise ValueError(f'Không thấy đề {exam_id} trong {course.id}/exams/')
    return hits[0]


def parse_exam(text: str) -> list[dict]:
    """[{n, body (md), options: [[letter, md]], multi: số đáp án cần chọn (1 nếu chọn một)}]."""
    out = []
    for chunk in re.split(r'(?m)^(?=###\s*Câu\s*\d+)', text)[1:]:
        m = re.match(r'###\s*Câu\s*(\d+)[^\n]*\n', chunk)
        if not m:
            continue
        body, options, fence = [], [], False
        for line in chunk[m.end():].splitlines():
            if line.strip().startswith('```'):
                fence = not fence
            o = None if fence else re.match(r'^([A-E])[.．)]\s*(.*)$', line)
            if o:
                options.append([o.group(1), o.group(2)])
            elif options:
                options[-1][1] += '\n' + line
            else:
                body.append(line)
        body_md = '\n'.join(body).strip()
        k = re.search(r'(\d|[二三２３]|two|three|hai|ba)\s*つ?\s*(?:選択|選んで)|(?:choose|select|chọn)\s+(\d|two|three|hai|ba)\b',
                      body_md, re.I)
        word = (k.group(1) or k.group(2)).lower() if k else '1'
        multi = int(word) if word.isdigit() else MULTI_WORDS.get(word, 1)
        out.append({'n': int(m.group(1)), 'body': body_md,
                    'options': [[L, t.strip()] for L, t in options], 'multi': multi})
    return out


def exam_meta(text: str) -> dict:
    first = text.splitlines()[0] if text.strip() else ''
    t = re.search(r'(\d+)\s*phút', first)
    return {'title': first.lstrip('# ').strip(), 'minutes': int(t.group(1)) if t else None}


def parse_key(text: str) -> dict:
    """{n: {answer: [..], domain, topic, difficulty, section}} từ <id>.key.md."""
    key = {}
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        if line.startswith('|') and len(c) >= 5 and c[0].isdigit():
            key[int(c[0])] = {'answer': sorted(set(re.findall(r'[A-E]', c[1].upper()))), 'domain': c[2],
                              'topic': c[3], 'difficulty': c[4], 'section': ''}
    for chunk in re.split(r'(?m)^(?=###\s*Câu\s*\d+)', text)[1:]:
        m = re.match(r'###\s*Câu\s*(\d+)[^\n]*\n', chunk)
        if m and int(m.group(1)) in key:
            key[int(m.group(1))]['section'] = chunk[m.end():].strip()
    return key


def parse_answer_string(s: str) -> tuple[dict, dict]:
    """"1A 2C 3BD 7B?" → ({1: ['A'], 3: ['B','D']}, {7: True})."""
    ans, guess = {}, {}
    for n, letters, q in re.findall(r'(\d+)\s*[-.:]?\s*([A-Ea-e](?:\s*,?\s*[A-Ea-e])*)?\s*(\?)?', s):
        if not letters and not q:
            continue
        ans[int(n)] = sorted(set(letters.upper().replace(',', '').replace(' ', '')))
        if q:
            guess[int(n)] = True
    return ans, guess


# ---------- chấm ----------

def _read_csv(path):
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    rows = list(csv.DictReader(io.StringIO(text)))
    header = next(csv.reader(io.StringIO(text)), [])
    return header, rows, raw.startswith(b'\xef\xbb\xbf'), (b'\r\n' in raw)


def _write_csv(path, header, rows, bom, crlf):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=header, lineterminator='\r\n' if crlf else '\n', extrasaction='ignore')
    w.writeheader()
    w.writerows(rows)
    path.write_bytes((b'\xef\xbb\xbf' if bom else b'') + buf.getvalue().encode('utf-8'))


def _target(course, exam_id, day):
    plan_path = course.dir / 'plan' / 'schedule.csv'
    if not plan_path.exists():
        return None
    _, plan, _, _ = _read_csv(plan_path)
    row = None
    if (m := re.match(r'mock-(\d)', exam_id)):
        row = next((r for r in plan if r['type'] == 'mock' and re.search(rf'/mock (?:\S+ )?{m.group(1)}(?:\D|$)', r['tasks'])), None)
    elif (m := re.match(r'full-(\d+)', exam_id)):
        fulls = [r for r in plan if re.search(r'/mock (?:\S+ )?full', r['tasks'])]
        k = int(m.group(1)) - 1
        row = fulls[k] if 0 <= k < len(fulls) else None
    else:
        row = next((r for r in plan if r['date'] == day), None)
    try:
        return float(row['target']) if row and row.get('target') else None
    except ValueError:
        return None


def _mode(exam_id):
    m = re.match(r'(diagnostic|quiz|weak|retry|mock|full)', exam_id)
    return m.group(1) if m else 'quiz'


def _quote_q(q):
    lines = [q['body'], ''] + [f"{L}. {t}" for L, t in q['options']]
    return '\n'.join(lines).strip()


def _key_parts(section):
    """Tách mục key thành {nhãn: nội dung} theo các dòng '- **Nhãn:** ...' (giữ dòng con)."""
    parts, cur = {}, None
    for line in section.splitlines():
        m = re.match(r'-\s*\*\*(.+?):\*\*\s*(.*)', line)
        if m:
            cur = m.group(1).strip()
            parts[cur] = m.group(2)
        elif cur:
            parts[cur] += '\n' + line
    return {k: v.strip() for k, v in parts.items()}


def grade(course, exam_id, answers: dict, guess: dict | None = None, seconds: int | None = None,
          retake: bool = False, day: str | None = None) -> dict:
    """Chấm và ghi file. answers: {n: [letters]} (n là int hoặc str). Trả tóm tắt cho trang web."""
    day = day or date.today().isoformat()
    guess = {int(k): bool(v) for k, v in (guess or {}).items()}
    answers = {int(k): sorted(set(x for x in v if re.fullmatch(r'[A-E]', str(x)))) for k, v in answers.items()}
    exam_md = find_exam(course, exam_id)
    key_md = exam_md.with_name(f'{exam_id}.key.md')
    if not key_md.exists():
        raise ValueError(f'Không thấy file đáp án của {exam_id}')
    questions = {q['n']: q for q in parse_exam(exam_md.read_text(encoding='utf-8-sig'))}
    key = parse_key(key_md.read_text(encoding='utf-8-sig'))
    if not key:
        raise ValueError(f'Không đọc được bảng đáp án của {exam_id}')
    results = list(exam_md.parent.glob(f'{exam_id}.result*.md'))
    if results and not retake:
        raise ValueError('Đề này đã chấm. Muốn làm lại thì chọn “Làm lại (retake)”.')

    cfg = course.cfg
    weights = cfg.get('section_weights') or {k: v.get('weight', 0) for k, v in cfg.get('sections', {}).items()}
    pass_pct = float(cfg.get('exam_format', {}).get('pass_score_pct', 72))
    short = cfg.get('exam_short', course.id.upper())

    rows, by_dom, by_topic = [], {}, {}
    for n in sorted(key):
        k, pick = key[n], answers.get(n, [])
        ok = bool(pick) and pick == k['answer']
        rows.append({'n': n, 'pick': pick, 'ok': ok, 'guess': guess.get(n, False), **k})
        for bucket, name in ((by_dom, k['domain']), (by_topic, (k['domain'], k['topic']))):
            b = bucket.setdefault(name, [0, 0])
            b[0] += 1
            b[1] += ok
    total, correct = len(rows), sum(r['ok'] for r in rows)
    pct = round(100 * correct / total) if total else 0
    guesses = [r for r in rows if r['guess']]
    mode = 'retake' if retake else _mode(exam_id)
    target = _target(course, exam_id, day)

    # progress/topic-stats.csv (không cộng khi retake) → % tích lũy theo domain cho ước lượng
    ts_path = course.dir / 'progress' / 'topic-stats.csv'
    header, stats, bom, crlf = _read_csv(ts_path) if ts_path.exists() else (
        ['topic', 'section', 'attempted', 'correct', 'accuracy_pct', 'last_date'], [], False, True)
    if not retake:
        idx = {r['topic']: r for r in stats}
        for (dom, topic), (att, cor) in by_topic.items():
            r = idx.get(topic)
            if not r:
                r = {'topic': topic, 'section': dom, 'attempted': '0', 'correct': '0', 'accuracy_pct': '', 'last_date': ''}
                stats.append(r)
                idx[topic] = r
            r['attempted'] = str(int(r.get('attempted') or 0) + att)
            r['correct'] = str(int(r.get('correct') or 0) + cor)
            r['accuracy_pct'] = str(round(100 * int(r['correct']) / int(r['attempted']))) if int(r['attempted']) else ''
            r['last_date'] = day
        _write_csv(ts_path, header, stats, bom, crlf)
    cum = {}
    for r in stats:
        a, c = int(r.get('attempted') or 0), int(r.get('correct') or 0)
        if a:
            x = cum.setdefault(r['section'], [0, 0])
            x[0] += a
            x[1] += c

    # ước lượng mức sẵn sàng
    est, wsum = 0.0, 0.0
    for dom, w in weights.items():
        if not w:
            continue
        e = 100 * by_dom[dom][1] / by_dom[dom][0] if dom in by_dom else None
        c = 100 * cum[dom][1] / cum[dom][0] if dom in cum else None
        v = (e if c is None else c if e is None else (e if total >= 40 else (e + c) / 2))
        if v is not None:
            est += w * v
            wsum += w
    est = round(est / wsum) if wsum else None
    err = 10 if total <= 20 else 6 if total >= 60 else 8
    P = int(pass_pct)
    level = (None if est is None else 'Chưa sẵn sàng' if est < P - 7 else f'Sát ngưỡng đậu (≈{P}%)' if est < P
             else 'Khá, cần củng cố' if est < P + 10 else 'Sẵn sàng')

    weak = [t for (d, t), (a, c) in by_topic.items() if a and 100 * c / a < 60]
    review = sorted(by_topic.items(), key=lambda kv: (kv[1][1] / kv[1][0], -kv[1][0]))[:3]
    review = [(d, t, a, c) for (d, t), (a, c) in review if c < a]

    # progress/scores.csv
    sc_path = course.dir / 'progress' / 'scores.csv'
    sh, srows, sbom, scrlf = _read_csv(sc_path) if sc_path.exists() else (
        ['date', 'type', 'id', 'topics', 'score_pct', 'correct', 'total', 'difficulty', 'weak_topics'], [], False, True)
    diffs = [int(r['difficulty']) for r in rows if str(r['difficulty']).isdigit()]
    difficulty = (re.match(r'mock-(\d)', exam_id).group(1) if re.match(r'mock-\d', exam_id)
                  else str(round(sum(diffs) / len(diffs))) if diffs else '')
    topics = 'ALL' if _mode(exam_id) in ('mock', 'full', 'diagnostic') else ';'.join(dict.fromkeys(r['topic'] for r in rows))
    srows.append({'date': day, 'type': mode, 'id': exam_id, 'topics': topics, 'score_pct': str(pct),
                  'correct': str(correct), 'total': str(total), 'difficulty': difficulty, 'weak_topics': ';'.join(weak)})
    _write_csv(sc_path, sh, srows, sbom, scrlf)

    # <id>.result.md
    n_res = len(results)
    res_path = exam_md.with_name(f'{exam_id}.result.md' if n_res == 0 else f'{exam_id}.result-{n_res + 1}.md')
    alias = (cfg.get('aliases') or [course.id])[0]
    fmt = lambda r: (''.join(r['pick']) or '—') + ('?' if r['guess'] else '')
    L = [f'# Kết quả {exam_id} — {pct}% ({correct}/{total}) · {day} · {short}',
         (f'**Target:** ≥ {target:g}% → {"ĐẠT" if pct >= target else "CHƯA ĐẠT"}' if target is not None else '**Target:** —')
         + f' · Thời gian: {round((seconds or 0) / 60)} phút · Đoán: {len(guesses)} câu (trúng {sum(r["ok"] for r in guesses)})'
         + (' · Làm lại đề cũ (retake), không cộng vào thống kê chủ đề' if retake else '') + ' · Chấm trên web',
         '', '## Bảng chấm', '', '| Câu | Bạn chọn | Đúng | ✓/✗ | Domain | Chủ đề |', '|---|---|---|---|---|---|']
    L += [f"| {r['n']} | {fmt(r)} | {''.join(r['answer'])} | {'✓' if r['ok'] else '✗'} | {r['domain']} | {r['topic']} |" for r in rows]
    L += ['', '## Thống kê theo domain và chủ đề', '', '| Domain | Chủ đề | Số câu | Đúng | % |', '|---|---|---|---|---|']
    L += [f'| {d} | {t} | {a} | {c} | {round(100 * c / a)}% |' for (d, t), (a, c) in sorted(by_topic.items())]
    L += ['', '## Ước lượng mức sẵn sàng', '']
    if est is None:
        L.append('Chưa đủ dữ liệu.')
    else:
        L.append(f'- Điểm dự báo: **{est}%** (± {err} điểm) → **{level}**. Ngưỡng đậu quy đổi ≈ {P}% (điểm scaled không tuyến tính, chỉ để tham khảo).')
        L.append('- Cách tính: Σ(trọng số domain × % đúng domain)' + (' — trộn 50/50 với % đúng tích lũy vì đề < 40 câu.' if total < 40 else '.'))
    L += ['', '## Chủ đề cần ôn tiếp', '']
    L += [f'- **{t}** ({d}): {c}/{a} đúng → `/hoc {alias} {t}` rồi `/quiz {alias} {t} 10`' for d, t, a, c in review] or ['- Không có chủ đề sai trong đề này.']
    L += ['', '## Giải thích chi tiết', '']
    for r in sorted(rows, key=lambda r: (r['ok'], r['n'])):
        q = questions.get(r['n'])
        parts = _key_parts(r['section'])
        mark = (f"### Câu {r['n']} ✗ (bạn chọn {''.join(r['pick']) or '—'} · đúng {''.join(r['answer'])})" if not r['ok']
                else f"### Câu {r['n']} ✓ (bạn chọn {''.join(r['pick'])})" + (' · đoán trúng — cần ôn lại dù đúng' if r['guess'] else ''))
        L += [mark, '']
        if q:
            L += ['\n'.join('> ' + x for x in _quote_q(q).splitlines()), '']
        if parts:
            L.append(f"- **{'Giải thích chi tiết' if not r['ok'] else 'Vì sao đúng'}:** {parts.get('Giải thích chi tiết', '')}")
            if parts.get('Vì sao các đáp án còn lại sai'):
                L.append(f"- **Vì sao các đáp án còn lại sai:** {parts['Vì sao các đáp án còn lại sai']}")
            if parts.get('Nguyên tắc được kiểm tra'):
                L.append(f"- **Bài học:** {parts['Nguyên tắc được kiểm tra']}")
            for extra in ('Thuật ngữ', 'Tài liệu'):
                if parts.get(extra):
                    L.append(f'- **{extra}:** {parts[extra]}')
        else:
            L.append(r['section'])
        L.append('')
    res_path.write_text('\n'.join(L).rstrip() + '\n', encoding='utf-8')
    return {'id': exam_id, 'score_pct': pct, 'correct': correct, 'total': total, 'target': target,
            'passed': (pct >= target) if target is not None else None, 'estimate': est, 'level': level,
            'result_file': res_path.name, 'result_page': f'{res_path.stem}.html', 'retake': retake,
            'wrong': [r['n'] for r in rows if not r['ok']]}


# ---------- kiểm soát lặp ----------

def _norm(text):
    text = re.sub(r'```[a-z]*', ' ', text.lower())
    return re.sub(r'[\s　、。,.:;!?！？「」『』()（）\[\]`*_>#-]+', ' ', text).strip()


def _sig(q):
    return _norm(q['body'] + ' ' + ' '.join(t for _, t in q['options']))


def _results_status(exam_md):
    """{n: True/False} của lần chấm gần nhất (đọc bảng chấm trong result*.md, không đọc key)."""
    files = sorted(exam_md.parent.glob(f'{exam_md.stem}.result*.md'),
                   key=lambda p: int((re.search(r'result-(\d+)', p.name) or [0, 1])[1]))
    status = {}
    if files:
        for line in files[-1].read_text(encoding='utf-8-sig').splitlines():
            c = [x.strip() for x in line.strip().strip('|').split('|')]
            if line.startswith('|') and len(c) >= 4 and c[0].isdigit() and c[3] in ('✓', '✗'):
                status[int(c[0])] = c[3] == '✓'
    return status


def overlap(course, exam_id) -> dict:
    new_md = find_exam(course, exam_id)
    new_qs = parse_exam(new_md.read_text(encoding='utf-8-sig'))
    old = []   # (folder, exam id, n, sig, status True/False/None)
    for md in sorted((course.dir / 'exams').glob('*/*.md')):
        if md.name.endswith('.key.md') or '.result' in md.name or md.stem == exam_id:
            continue
        st = _results_status(md)
        for q in parse_exam(md.read_text(encoding='utf-8-sig')):
            old.append((md.parent.name, md.stem, q['n'], _sig(q), st.get(q['n'])))
    # trạng thái "đang sai": lần làm gần nhất của cụm câu giống nhau là sai
    def latest_status(sig):
        hits = [o for o in old if o[4] is not None and SequenceMatcher(None, sig, o[3]).ratio() >= SIMILAR]
        return sorted(hits)[-1][4] if hits else None
    repeats, wrong_repeats = [], []
    for q in new_qs:
        s = _sig(q)
        best = max(((SequenceMatcher(None, s, o[3]).ratio(), o) for o in old
                    if SequenceMatcher(None, s, o[3]).quick_ratio() >= SIMILAR), default=(0, None))
        if best[0] >= SIMILAR:
            item = {'n': q['n'], 'match': f'{best[1][1]}#{best[1][2]}', 'similarity': round(best[0] * 100)}
            (wrong_repeats if latest_status(s) is False else repeats).append(item)
    total = len(new_qs) or 1
    ratio = len(repeats) / total
    return {'id': exam_id, 'total': len(new_qs), 'repeats': repeats, 'wrong_repeats': wrong_repeats,
            'ratio_pct': round(100 * ratio), 'limit_pct': round(100 * MAX_REPEAT), 'ok': ratio <= MAX_REPEAT,
            'max_allowed': int(MAX_REPEAT * total)}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    o = sub.add_parser('overlap')
    o.add_argument('--course', '-c', required=True)
    o.add_argument('id')
    o.add_argument('--json', action='store_true')
    g = sub.add_parser('grade')
    g.add_argument('--course', '-c', required=True)
    g.add_argument('id')
    g.add_argument('answers')
    g.add_argument('--seconds', type=int)
    g.add_argument('--retake', action='store_true')
    a = ap.parse_args()
    course = resolve(a.course)
    if a.cmd == 'overlap':
        r = overlap(course, a.id)
        if a.json:
            print(json.dumps(r, ensure_ascii=False))
        else:
            print(f"[{course.cfg.get('exam_short', course.id)}] {a.id}: lặp {len(r['repeats'])}/{r['total']} câu = {r['ratio_pct']}% "
                  f"(giới hạn {r['limit_pct']}%, tối đa {r['max_allowed']} câu) → {'OK' if r['ok'] else 'VƯỢT'}")
            for x in r['repeats']:
                print(f"  Câu {x['n']} ≈ {x['match']} ({x['similarity']}%)")
            for x in r['wrong_repeats']:
                print(f"  Câu {x['n']} ≈ {x['match']} ({x['similarity']}%) — câu đang sai, được lặp, không tính")
        return 0 if r['ok'] else 1
    ans, gs = parse_answer_string(a.answers)
    r = grade(course, a.id, ans, gs, a.seconds, a.retake)
    print(json.dumps({k: v for k, v in r.items()}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
