"""Dữ liệu cá nhân của người học: learner.json (quỹ phút, ngôn ngữ, trạng thái + ngày của từng khóa) và file cá nhân của khóa.

    python scripts/learner.py init [--quiet]          # tạo learner.json + file cá nhân còn thiếu của mọi khóa (hook SessionStart gọi)
    python scripts/learner.py show [--json]           # hồ sơ, quỹ phút, ngôn ngữ, trạng thái các khóa
    python scripts/learner.py lang [--course <id>] [--lesson vi] [--quiz ja] [--flashcard vi] [--reset]
    python scripts/learner.py budget [--weekday 45] [--weekend 90] [--weekday-cap 75] [--weekend-cap 135]
                                     [--reminder 21:00] [--timezone Asia/Tokyo]
    python scripts/learner.py course <id> [--status draft|active|paused|done] [--start-date yyyy-MM-dd]
                                     [--exam-date yyyy-MM-dd] [--tentative | --confirmed]
    python scripts/learner.py maintainer --on|--off   # máy của người duy trì repo: hiện khung commit / push trên web
    python scripts/learner.py reset [--yes] [--no-backup] [--backup-dir <thư mục>]
                                      # xóa TOÀN BỘ dữ liệu cá nhân trên máy → trạng thái vừa clone (chưa khởi tạo).
                                      # Không --yes: chỉ liệt kê. Trước khi xóa nén tất cả vào zip NGOÀI thư mục repo.
                                      # Chỉ chạy bằng tay — không có trên trang web.

learner.json và learner.md không đưa lên git; người clone repo lần đầu nhận mọi khóa ở trạng thái draft, chưa có lịch.
Ngôn ngữ: lesson = bài học + giải thích đề + note Skilljar · quiz = câu hỏi và lựa chọn · flashcard = thẻ ôn.
Mã hỗ trợ: vi, ja, en (mã khác vẫn ghi được nhưng chưa kiểm thử).
"""
import argparse
import json
import os
import re
import shutil
import stat
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from courselib import (LANG_KEYS, LANG_NAMES, LEARNER_JSON, PROFILE_MD, ROOT, all_courses, course_languages,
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


# ---------- reset: về trạng thái vừa clone ----------
COURSE_PERSONAL = ('plan', 'progress', 'exams', 'reports', 'flashcards', 'docs')
KEEP_IN_NOTES = {'release-updates.md'}   # file của repo khung trong thư mục notes/


def reset_targets() -> list[Path]:
    """Mọi dữ liệu cá nhân trên máy (khớp .gitignore). File của repo khung (git theo dõi) không bao giờ nằm trong danh sách."""
    out = [ROOT / p for p in ('learner.json', 'learner.md', '.line-secret.json', '.slack-secret.json',
                              '.data-git', '.data-git.tmp', 'courses/index.html', 'courses/assets')]
    for d in sorted(p for p in (ROOT / 'courses').glob('*') if p.is_dir()):
        out += [d / part for part in COURSE_PERSONAL]
        if (d / 'notes').is_dir():
            out += sorted(p for p in (d / 'notes').iterdir() if p.name not in KEEP_IN_NOTES)
        out += sorted(d.glob('Lich-hoc-*.xlsx'))
    out += sorted((ROOT / '.github' / 'workflows').glob('data-*.yml'))
    out += sorted((ROOT / '.cache').glob('*jobs'))          # log job chạy từ trang web (chứa nội dung bài học)
    out += sorted(ROOT.glob('*.log')) + sorted((ROOT / 'docs').glob('*.pdf'))
    return [p for p in out if p.exists()]


def count_files(p: Path) -> int:
    return sum(len(files) for _, _, files in os.walk(p)) if p.is_dir() else 1


def pending_backup() -> int | None:
    """Số file chưa sao lưu sang repo dữ liệu (không cần mạng). None = chưa bật sao lưu hoặc không đọc được."""
    if not (ROOT / '.data-git').exists():
        return None
    try:
        import data_sync
        staged = data_sync.stage()
        data_sync.git('reset', '-q')
        return len(staged)
    except Exception:
        return None


def archive(targets: list[Path], dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    zpath = dest_dir / f'{ROOT.name}-reset-{datetime.now():%Y%m%d-%H%M%S}.zip'
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for t in targets:
            files = [Path(r) / f for r, _, fs in os.walk(t) for f in fs] if t.is_dir() else [t]
            for f in files:
                z.write(f, f.relative_to(ROOT).as_posix())
    return zpath


def remove(p: Path):
    def force(func, path, *_):          # file chỉ đọc (pack của git trên Windows)
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if p.is_dir():
        if sys.version_info >= (3, 12):
            shutil.rmtree(p, onexc=force)
        else:
            shutil.rmtree(p, onerror=force)
    else:
        try:
            p.unlink()
        except PermissionError:
            os.chmod(p, stat.S_IWRITE)
            p.unlink()


def cmd_reset(a):
    if os.environ.get('CCD_WEB_JOB'):
        raise SystemExit('reset chỉ chạy bằng tay trong terminal, không chạy từ trang web.')
    targets = reset_targets()
    if not targets:
        print('Không có dữ liệu cá nhân nào — repo đang ở trạng thái vừa clone.')
        return
    total = 0
    print('Sẽ xóa (dữ liệu cá nhân trên máy này):')
    for t in targets:
        n = count_files(t)
        total += n
        print(f'  {t.relative_to(ROOT).as_posix()}{"/" if t.is_dir() else ""}' + (f'  ({n} file)' if t.is_dir() else ''))
    print(f'Tổng: {len(targets)} mục, {total} file. File của repo khung (git theo dõi) không bị đụng.')
    warn = []
    pend = pending_backup()
    if (ROOT / '.data-git').exists():
        warn.append('.data-git/ (liên kết repo sao lưu) bị xóa; repo dữ liệu trên GitHub KHÔNG bị đụng'
                    + (f' — còn {pend} file CHƯA sao lưu lên đó' if pend else '')
                    + '. Dùng lại: python scripts/data_sync.py clone <url>.')
    if any(p.name.endswith('-secret.json') for p in targets):
        warn.append('token LINE / Slack (.line-secret.json, .slack-secret.json) bị xóa.')
    for w in warn:
        print('⚠ ' + w)
    dest = Path(a.backup_dir).resolve() if a.backup_dir else ROOT.parent
    if not a.yes:
        print('\nChưa xóa gì. Chạy lại với --yes để thực hiện'
              + (' (KHÔNG có bản sao lưu zip).' if a.no_backup else f' (sao lưu trước vào zip ở {dest}).'))
        return
    if not a.no_backup:
        try:
            dest.relative_to(ROOT)
            raise SystemExit('--backup-dir phải nằm ngoài thư mục repo (nếu không, zip cũng là dữ liệu cá nhân trong repo).')
        except ValueError:
            pass
        zpath = archive(targets, dest)
        print(f'✓ Sao lưu: {zpath} ({zpath.stat().st_size // 1024} KB) — khôi phục: giải nén vào {ROOT}')
    failed = []
    for t in targets:
        try:
            remove(t)
        except OSError as e:
            failed.append(f'{t.relative_to(ROOT).as_posix()}: {e}')
    if failed:
        print('⚠ Không xóa được (đóng chương trình đang mở file rồi chạy lại):\n  ' + '\n  '.join(failed))
        raise SystemExit(1)
    print('✓ Đã xóa toàn bộ dữ liệu cá nhân — repo về trạng thái vừa clone (chưa khởi tạo).\n'
          'Tiếp theo: mở lại Claude Code rồi /hoso, hoặc python scripts/export_notes_html.py → mở courses/index.html '
          '(Bước 0 khôi phục dữ liệu / Bước 1 khởi tạo hồ sơ).\n'
          'Không xóa: tác vụ nhắc học của Windows Task Scheduler (nếu đã cài bằng setup-reminder.ps1) và repo dữ liệu trên GitHub.')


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
    p = sub.add_parser('reset', help='xóa toàn bộ dữ liệu cá nhân → trạng thái vừa clone (không --yes: chỉ liệt kê)')
    p.add_argument('--yes', action='store_true', help='xóa thật')
    p.add_argument('--no-backup', action='store_true', help='không tạo zip sao lưu trước khi xóa')
    p.add_argument('--backup-dir', help='thư mục đặt zip (ngoài repo; mặc định: thư mục cha của repo)')
    a = ap.parse_args()
    {'init': cmd_init, 'show': cmd_show, 'lang': cmd_lang, 'budget': cmd_budget, 'course': cmd_course,
     'maintainer': cmd_maintainer, 'reset': cmd_reset}[a.cmd](a)


if __name__ == '__main__':
    main()
