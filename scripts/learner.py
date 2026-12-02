"""Dữ liệu cá nhân của người học: learner.json (quỹ phút, ngôn ngữ, trạng thái + ngày của từng khóa) và file cá nhân của khóa.

    python scripts/learner.py init [--quiet]          # tạo learner.json + file cá nhân còn thiếu của mọi khóa (hook SessionStart gọi)
    python scripts/learner.py show [--json]           # hồ sơ, quỹ phút, ngôn ngữ, trạng thái các khóa
    python scripts/learner.py lang [--course <id>] [--lesson vi] [--quiz ja] [--flashcard vi] [--reset]
    python scripts/learner.py budget [--weekday 45] [--weekend 90] [--weekday-cap 75] [--weekend-cap 135]
                                     [--reminder 21:00] [--timezone Asia/Tokyo]
    python scripts/learner.py course <id> [--status draft|active|paused|done] [--start-date yyyy-MM-dd]
                                     [--exam-date yyyy-MM-dd] [--tentative | --confirmed]
    python scripts/learner.py maintainer --on|--off   # máy của người duy trì repo: hiện khung commit / push trên web

learner.json và learner.md không đưa lên git; người clone repo lần đầu nhận mọi khóa ở trạng thái draft, chưa có lịch.
Ngôn ngữ: lesson = bài học + giải thích đề + note Skilljar · quiz = câu hỏi và lựa chọn · flashcard = thẻ ôn.
Mã hỗ trợ: vi, ja, en (mã khác vẫn ghi được nhưng chưa kiểm thử).
"""
import argparse
import json
import re
import sys

from courselib import (LANG_KEYS, LANG_NAMES, LEARNER_JSON, PROFILE_MD, all_courses, course_languages,
                       ensure_course_files, init_learner_state, learner_state, registry, save_learner_state,
                       set_course_state)

STATUSES = ('draft', 'active', 'paused', 'done')
DATE = re.compile(r'\d{4}-\d{2}-\d{2}')


def lang_label(code):
    return f'{code} ({LANG_NAMES[code]})' if code in LANG_NAMES else code


def cmd_init(a):
    log = (lambda *_: None) if a.quiet else print
    if not LEARNER_JSON.exists():
        save_learner_state(init_learner_state())
        log('tạo learner.json (mặc định — chạy /hoso để cá nhân hóa)')
    # khóa chưa có trong learner.json mặc định là draft (không cần ghi)
    for c in all_courses():
        ensure_course_files(c.dir, c.cfg, log)
    if not PROFILE_MD.exists():
        log('chưa có learner.md — chạy /hoso trong Claude Code để mô tả bản thân')


def cmd_show(a):
    reg = registry()
    if a.json:
        out = {'profile': PROFILE_MD.exists(), 'learner': reg['learner'],
               'courses': [{**e, 'languages': course_languages(e['id'], reg)} for e in reg['courses']]}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    L = reg['learner']
    print(f'Hồ sơ learner.md: {"có" if PROFILE_MD.exists() else "CHƯA CÓ → /hoso"} · learner.json: {"có" if LEARNER_JSON.exists() else "chưa có"}'
          + (' · maintainer' if L.get('maintainer') else ''))
    print(f'Quỹ phút: ngày thường {L["weekday_minutes"]} (trần {L["weekday_cap"]}) · cuối tuần {L["weekend_minutes"]} '
          f'(trần {L["weekend_cap"]}) · nhắc {L["reminder_time"]} · {L["timezone"]}')
    for r in L.get('constraints', []):
        print(f'  ràng buộc {r.get("from")} → {r.get("to")}: ≤ {r.get("max_minutes")} phút ({r.get("reason", "")})')
    print('Ngôn ngữ: ' + ' · '.join(f'{k} {lang_label(L["languages"].get(k, ""))}' for k in LANG_KEYS))
    for e in sorted(reg['courses'], key=lambda e: int(e.get('order', 99))):
        own = e.get('languages')
        dates = f'{e.get("start_date") or "?"} → {e.get("exam_date") or "?"}' + (' (tạm đặt)' if e.get('exam_date_tentative') else '')
        print(f'- {e["id"]}: {e["status"]} · {dates}' + (f' · ngôn ngữ riêng {own}' if own else ''))


def cmd_lang(a):
    vals = {k: getattr(a, k) for k in LANG_KEYS if getattr(a, k)}
    if a.course:
        cid = next((c.id for c in all_courses() if c.id == a.course or a.course in c.cfg.get('aliases', [])), None)
        if not cid:
            raise SystemExit(f'không có khóa {a.course}')
        if a.reset:
            set_course_state(cid, languages=None)
        else:
            cur = (learner_state().get('courses', {}).get(cid, {}).get('languages') or {})
            set_course_state(cid, languages={**cur, **vals})
        print(f'{cid}: ' + ' · '.join(f'{k} {lang_label(v)}' for k, v in course_languages(cid).items()))
        return
    st = learner_state() or init_learner_state()
    langs = st.setdefault('learner', {}).setdefault('languages', {})
    if a.reset:
        st['learner'].pop('languages', None)
    else:
        langs.update(vals)
    save_learner_state(st)
    print('Ngôn ngữ chung: ' + ' · '.join(f'{k} {lang_label(v)}' for k, v in registry()['learner']['languages'].items()))


def cmd_budget(a):
    st = learner_state() or init_learner_state()
    L = st.setdefault('learner', {})
    for key, val in (('weekday_minutes', a.weekday), ('weekend_minutes', a.weekend), ('weekday_cap', a.weekday_cap),
                     ('weekend_cap', a.weekend_cap), ('reminder_time', a.reminder), ('timezone', a.timezone)):
        if val is not None:
            L[key] = val
    if L.get('weekday_cap', 0) < L.get('weekday_minutes', 0) or L.get('weekend_cap', 0) < L.get('weekend_minutes', 0):
        raise SystemExit('trần phút phải ≥ quỹ phút thường lệ')
    save_learner_state(st)
    cmd_show(argparse.Namespace(json=False))


def cmd_maintainer(a):
    st = learner_state() or init_learner_state()
    if a.on:
        st.setdefault('learner', {})['maintainer'] = True
    else:
        st.setdefault('learner', {}).pop('maintainer', None)
    save_learner_state(st)
    print('maintainer: ' + ('bật — trang cổng hiện khung 🔁 Đồng bộ GitHub (chạy lại export_notes_html.py)' if a.on else 'tắt'))


def cmd_course(a):
    c = next((c for c in all_courses() if c.id == a.id or a.id in c.cfg.get('aliases', [])), None)
    if not c:
        raise SystemExit(f'không có khóa {a.id} trong courses.json')
    fields = {}
    if a.status:
        fields['status'] = a.status
    for key, val in (('start_date', a.start_date), ('exam_date', a.exam_date)):
        if val:
            if not DATE.fullmatch(val):
                raise SystemExit(f'{key} phải có dạng yyyy-MM-dd')
            fields[key] = val
    if a.tentative:
        fields['exam_date_tentative'] = True
    if a.confirmed:
        fields['exam_date_tentative'] = None
    s = fields.get('start_date', c.cfg.get('start_date'))
    e = fields.get('exam_date', c.cfg.get('exam_date'))
    if s and e and s >= e:
        raise SystemExit('ngày bắt đầu phải trước ngày thi')
    if fields.get('status') == 'active' and not (s and e):
        raise SystemExit('khóa active cần có start_date và exam_date')
    print(json.dumps({c.id: set_course_state(c.id, **fields)}, ensure_ascii=False))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('init')
    p.add_argument('--quiet', action='store_true')
    p = sub.add_parser('show')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('lang')
    p.add_argument('--course')
    for k in LANG_KEYS:
        p.add_argument(f'--{k}')
    p.add_argument('--reset', action='store_true', help='bỏ thiết lập (về mặc định chung / mặc định của repo)')
    p = sub.add_parser('budget')
    p.add_argument('--weekday', type=int)
    p.add_argument('--weekend', type=int)
    p.add_argument('--weekday-cap', type=int)
    p.add_argument('--weekend-cap', type=int)
    p.add_argument('--reminder')
    p.add_argument('--timezone')
    p = sub.add_parser('course')
    p.add_argument('id')
    p.add_argument('--status', choices=STATUSES)
    p.add_argument('--start-date')
    p.add_argument('--exam-date')
    g = p.add_mutually_exclusive_group()
    g.add_argument('--tentative', action='store_true')
    g.add_argument('--confirmed', action='store_true')
    p = sub.add_parser('maintainer')
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--on', action='store_true')
    g.add_argument('--off', action='store_true')
    a = ap.parse_args()
    {'init': cmd_init, 'show': cmd_show, 'lang': cmd_lang, 'budget': cmd_budget, 'course': cmd_course,
     'maintainer': cmd_maintainer}[a.cmd](a)


if __name__ == '__main__':
    main()
