"""Server cục bộ cho các trang HTML có lưu dữ liệu (tự đánh giá, câu mẫu, làm đề). Chỉ dùng thư viện chuẩn Python.

    python scripts/notes_server.py --ensure    # bật chạy ngầm nếu chưa chạy rồi thoát ngay (hook SessionStart gọi lệnh này)
    python scripts/notes_server.py             # chạy ở cửa sổ hiện tại (Ctrl+C để dừng)
    python scripts/notes_server.py --stop      # dừng server đang chạy ngầm
    python scripts/notes_server.py --url f     # in địa chỉ các trang của một khóa

Phục vụ thư mục courses/ tại http://127.0.0.1:<cổng>/ (cổng đầu tiên còn trống trong 8765–8769), chỉ nghe 127.0.0.1.
    GET  /api/ping                         → {"app": "ccd-notes", ...}
    POST /api/<khóa>/self-assessment       {scores, notes} → notes/self-assessment.md
    POST /api/<khóa>/samples               {done}          → notes/self-assessment.md (mục Câu mẫu) + notes/traps.md
    POST /api/<khóa>/job                   {kind, key, ...} → chạy ngầm `claude -p "/<lệnh> ..."` (Claude Code CLI, không dùng
                                           API key): hoc | quiz | mock (chỉ ra đề) | checkin | lich (key = ngày) · tiendo
                                           (key = ngay|tuan|full). Mỗi lần 1 job; log trong .cache/jobs/
    POST /api/<khóa>/course                {start_date, exam_date, tentative} → learner.json (chỉ khóa draft/paused)
                                           job plan (coach lập lịch → schedule.proposed.csv) · activate (/khoa batdau, áp dụng
                                           lịch đề xuất khi người học bấm nút — nút chính là xác nhận)
                                           khóa active: job examdate (/khoa ngaythi; đổi ngày → coach đề xuất lịch),
                                           applyplan (áp dụng schedule.proposed.csv); POST /api/<khóa>/discard bỏ đề xuất
    GET  /api/<khóa>/job                   → các job: state running/done/failed, page (bài học / trang làm bài), output
    POST /api/<khóa>/exam                  {id, answers, guess, seconds, retake}
                                           → chấm (exam_web.grade, đọc key sau khi nộp) → <id>.result*.md, scores.csv,
                                             topic-stats.csv, rồi xuất docx kết quả + HTML ngay trước khi trả lời
    GET  /api/git                          → git_sync.state(): nhánh, file sẽ commit, file cá nhân bị chặn (chỉ maintainer)
    POST /api/learner                      {profile: {mục: nội dung}, languages, weekday_minutes, ..., timezone} → learner.md +
                                           learner.json (khởi tạo / sửa hồ sơ trên cổng web, không gọi Claude)
    GET  /api/data                         → data_sync.info(): đã kết nối repo dữ liệu private chưa, URL, số file chưa sao lưu
    POST /api/data                         {action: init|clone|push|pull, url} → scripts/data_sync.py (sao lưu / khôi phục
                                           dữ liệu cá nhân); clone / pull xong thì tạo file còn thiếu và xuất lại HTML
    POST /api/git                          {message, push} → git_sync.commit (chỉ phần dùng chung theo .gitignore; chỉ maintainer)
    POST /api/<khóa>/agenda                {date, done: [chỉ số mục]} → progress/agenda.json (tick agenda của buổi; xong hết thì
                                           trang hiện nút ✅ Check-in), xuất lại HTML của khóa
    POST /api/ui                           {lang: ja|en|vi} → learner.json learner.ui_lang (ngôn ngữ giao diện, nút 🌐)
    POST /api/export                       {course?} → nút 🔄 Cập nhật trang: chạy lại export_notes_html.py (một khóa, hoặc
                                           mọi khóa đang học + cổng khi không truyền course)
Sau mỗi lần ghi, xuất lại HTML của khóa (export_notes_html.py) sau vài giây.
Không phục vụ *.key.md (đáp án) và file .bak.
"""
import argparse
import csv
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from courselib import (PROFILE_MD, ROOT, agenda_items, agenda_status, is_maintainer, registry, resolve,  # noqa: E402
                       save_agenda, save_exam_day, save_profile, save_settings, set_course_state,
                       annotate_flashcards, set_ui_lang, source_lang, translation_file, translation_source, UI_LANGS,
                       schedule_strings)
from selfcheck import apply_samples, apply_self_assessment  # noqa: E402
from exam_web import grade  # noqa: E402
import git_sync  # noqa: E402
import data_sync  # noqa: E402

PORTS = range(8765, 8770)
APP = 'ccd-notes'
SERVE_DIR = ROOT / 'courses'
MAX_BODY = 1 << 20
EXPORT_LOCK = threading.Lock()
GIT_LOCK = threading.Lock()
DATA_LOCK = threading.Lock()


def find_running():
    """Cổng của server đang chạy cho đúng dự án này, hoặc None."""
    for port in PORTS:
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/ping', timeout=0.5) as r:
                j = json.loads(r.read().decode('utf-8'))
            if j.get('app') == APP and j.get('root') == str(ROOT):
                return port
        except Exception:
            continue
    return None


class Exporter:
    """Gom các lần ghi liên tiếp, chạy export_notes_html.py một lần cho mỗi khóa sau `delay` giây."""

    def __init__(self, delay=3.0):
        self.delay, self.timers, self.lock = delay, {}, threading.Lock()

    def schedule(self, course_id):
        with self.lock:
            if course_id in self.timers:
                self.timers[course_id].cancel()
            t = threading.Timer(self.delay, self.run, args=(course_id,))
            t.daemon = True
            self.timers[course_id] = t
            t.start()

    def run(self, course_id):
        with self.lock:
            self.timers.pop(course_id, None)
        export_now(course_id)


def export_now(course_id, exam_id=None):
    """Xuất HTML của khóa (và docx kết quả của đề nếu có), tuần tự để hai lần xuất không chồng nhau."""
    with EXPORT_LOCK:
        quiet = dict(cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if exam_id:
            subprocess.run([sys.executable, str(ROOT / 'scripts' / 'export_exam_docx.py'), '--course', course_id, exam_id], **quiet)
        subprocess.run([sys.executable, str(ROOT / 'scripts' / 'export_notes_html.py'), '--course', course_id], **quiet)


def export_pages(course_id=''):
    """Xuất lại HTML theo yêu cầu từ trang: một khóa (kèm cổng), hoặc mọi khóa đang học + cổng."""
    args = [sys.executable, str(ROOT / 'scripts' / 'export_notes_html.py')]
    if course_id == '__portal__':
        args.append('--portal')
    elif course_id:
        try:
            args += ['--course', resolve(course_id).id]
        except SystemExit as e:
            raise ValueError(str(e))
    with EXPORT_LOCK:
        try:
            r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace',
                               env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}, timeout=600)
        except subprocess.TimeoutExpired:
            return 500, {'ok': False, 'error': 'xuất HTML quá 10 phút'}
    if r.returncode:
        tail = (r.stderr or r.stdout).strip().splitlines()
        return 500, {'ok': False, 'error': tail[-1] if tail else f'export_notes_html.py lỗi {r.returncode}'}
    return 200, {'ok': True}


# ---------- chạy lệnh Claude Code từ trang web (claude -p, không dùng API key) ----------
# Mỗi lần chỉ 1 job (tránh hai lần ghi chồng vào cùng file). Log: .cache/jobs/.

JOBS, JOB_LOCK = {}, threading.Lock()      # (course_id, kind, key) → {kind, key, state, started, log, error, page, output}
JOB_TIMEOUT = 40 * 60
KINDS = ('hoc', 'quiz', 'mock', 'checkin', 'lich', 'tiendo', 'plan', 'activate', 'examdate', 'applyplan', 'flashcard',
         'translate')
NO_LESSON_TYPES = {'mock', 'quiz', 'exam', 'setup', 'rest'}
ALLOWED_TOOLS = [
    'Read', 'Write', 'Edit', 'Glob', 'Grep', 'WebSearch', 'WebFetch', 'Agent', 'Task', 'Skill', 'SendMessage',
    'Bash(python scripts/export_notes_html.py:*)', 'Bash(python scripts/check_note.py:*)',
    'Bash(python scripts/export_exam_docx.py:*)', 'Bash(python scripts/exam_web.py:*)',
    'Bash(python scripts/export_schedule_xlsx.py:*)', 'Bash(python scripts/notes_server.py:*)',
    'Bash(powershell -NoProfile -ExecutionPolicy Bypass -File scripts/status.ps1:*)',
    'Bash(powershell -NoProfile -ExecutionPolicy Bypass -File scripts/day.ps1:*)',
    'Bash(python scripts/learner.py:*)', 'Bash(python scripts/new_course.py:*)', 'Bash(python scripts/data_sync.py:*)',
    'Bash(git status:*)',
]
WEB_NOTE = ('(Yêu cầu gửi từ trang web, chạy không tương tác: không dùng AskUserQuestion, không hỏi lại người học; '
            'chỗ nào mơ hồ thì chọn phương án hợp lý nhất theo CLAUDE.md / COURSE.md. Câu trả lời cuối hiển thị trên trang web: '
            'viết ngắn gọn bằng markdown.)')


def claude_cmd():
    """Lệnh claude: biến môi trường CCD_CLAUDE_CMD (JSON list, để kiểm thử) hoặc claude trong PATH / ~/.local/bin."""
    if os.environ.get('CCD_CLAUDE_CMD'):
        return json.loads(os.environ['CCD_CLAUDE_CMD'])
    exe = shutil.which('claude') or next((str(p) for p in (Path.home() / '.local' / 'bin').glob('claude*')
                                          if p.suffix in ('', '.exe', '.cmd')), None)
    return [exe] if exe else None


def schedule_row(course, day):
    with (course.dir / 'plan' / 'schedule.csv').open(encoding='utf-8-sig', newline='') as f:
        return next((r for r in csv.DictReader(f) if r['date'] == day), None)


def day_page(course, day):
    folder = course.dir / 'notes' / 'html' / day.replace('-', '')
    pages = sorted(folder.glob('*.html')) if folder.exists() else []
    return f'{folder.name}/{pages[0].name}' if pages else None


def exam_ids(course):
    return {m.stem for m in (course.dir / 'exams').glob('*/*.md') if '.key' not in m.name and '.result' not in m.name}


def _with_alias(course, args):
    first = args.split()[0].lower() if args.split() else ''
    if first in [course.id] + [a.lower() for a in course.cfg.get('aliases', [])]:
        return args
    return f"{(course.cfg.get('aliases') or [course.id])[0]} {args}".strip()


def _task_cmd(row, name):
    m = re.search(rf'/{name}\s+([^;:(]+)', row['tasks'])
    return m.group(1).strip() if m else None


def _need_date(day):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day or ''):
        raise ValueError('ngày không hợp lệ')


def build_job(course, kind, key, data):
    """→ (prompt, hàm kiểm tra kết quả () -> (ok, page)). Ném ValueError nếu yêu cầu không hợp lệ."""
    if kind in ('plan', 'activate'):
        return course_job(course, kind)
    if kind in ('examdate', 'applyplan'):
        return active_course_job(course, kind, data)
    if kind == 'translate':
        return translate_job(course, data)
    if kind == 'tiendo' and key == 'replan':
        return replan_job(course, data)
    if kind == 'tiendo':
        if key not in ('ngay', 'tuan', 'full'):
            raise ValueError('chế độ tiến độ: ngay | tuan | full | replan')
        return f'/tiendo {_with_alias(course, key)}\n\n{WEB_NOTE} Không replan, không đổi schedule.csv.', None
    _need_date(key)
    row = schedule_row(course, key)
    if not row:
        raise ValueError(f'không có buổi học ngày {key} trong lịch')
    if kind == 'lich':
        return f'/lich {_with_alias(course, key)}\n\n{WEB_NOTE}', None
    if kind == 'hoc':
        if row['type'] in NO_LESSON_TYPES or row['topic'] == 'Tổng hợp':
            raise ValueError(f'buổi {key} là {row["type"]}, không có bài học mới')
        if day_page(course, key):
            raise ValueError(f'buổi {key} đã có bài học')
        args = _with_alias(course, _task_cmd(row, 'hoc') or row['topic'])
        prompt = (f'/hoc {args}\n\n{WEB_NOTE} Soạn bài cho buổi {key} — {row["title"]}. Nhiệm vụ của ngày: {row["tasks"]}. '
                  f'Làm đủ các bước của skill /hoc, gồm chạy `python scripts/export_notes_html.py --course {course.id}` ở cuối.')
        return prompt, lambda: (bool(day_page(course, key)), day_page(course, key))
    if kind == 'flashcard':
        if not day_page(course, key):
            raise ValueError(f'buổi {key} chưa có bài học')
        prompt = (f'{WEB_NOTE} Bổ sung flashcard cho bài học buổi {key} — {row["title"]} (khóa {course.id}, chủ đề '
                  f'{row["topic"]}, nhiệm vụ: {row["tasks"]}). Gọi agent ccd-tutor với course = courses/{course.id} và languages '
                  f'của khóa (`python scripts/learner.py show --json`): đọc note của chủ đề trong courses/{course.id}/notes/ (phần '
                  f'của buổi này), so với courses/{course.id}/flashcards/flashcards.md, thêm thẻ cho các ý trọng tâm và bẫy đề thi '
                  f'CHƯA có thẻ (không trùng thẻ cũ, đúng nhóm flashcard_groups trong course.json); đã đủ thì không thêm. '
                  f'Sau đó chạy `python scripts/export_notes_html.py --course {course.id}`. Trả lời: số thẻ đã thêm theo nhóm.')
        return prompt, None
    if kind in ('quiz', 'mock'):
        args = _task_cmd(row, kind)
        if not args and kind == 'quiz' and data.get('from') == 'lesson':   # nút 📝 Tạo quiz trên trang bài học
            if not day_page(course, key):
                raise ValueError(f'buổi {key} chưa có bài học')
            args = f'{row["topic"]} 10'
        if not args:
            raise ValueError(f'buổi {key} không có lệnh /{kind} trong nhiệm vụ')
        args = _with_alias(course, args)
        before = exam_ids(course)
        expect = None
        if kind == 'mock' and (m := re.search(r'\b([1-6]|full)\b', args)):
            expect = f'mock-{m.group(1)}' if m.group(1) != 'full' else None
        prompt = (f'/{kind} {args}\n\n{WEB_NOTE} Chỉ RA ĐỀ cho buổi {key}: gọi ccd-examiner, kiểm tra lặp '
                  f'(`python scripts/exam_web.py overlap`), xuất docx và HTML. KHÔNG hỏi câu hỏi trong chat — người học làm '
                  f'trên trang web. Đề đã có kết quả thì tạo biến thể mới (vd `<id>-b`). Trả lời: id đề, số câu, thời gian gợi ý.')

        def check():
            new = sorted(exam_ids(course) - before)
            eid = new[-1] if new else (expect if expect in exam_ids(course) else None)
            if eid:   # nhớ đề thuộc buổi nào (lịch và trang bài học của buổi hiện link đề)
                save_exam_day(course.dir, eid, key)
            return bool(eid), (f'exams/{eid}.html' if eid else None)
        return prompt, check
    if kind == 'checkin':
        if key > time.strftime('%Y-%m-%d'):
            raise ValueError('chỉ check-in được ngày hôm nay hoặc trước đó')
        status = data.get('status')
        if status not in ('done', 'partial', 'skipped'):
            raise ValueError('trạng thái: done | partial | skipped')
        minutes = int(data.get('minutes') or 0)
        conf = int(data.get('confidence') or 0)
        if status != 'skipped' and not (0 < minutes <= 600 and 1 <= conf <= 4):
            raise ValueError('cần số phút (1–600) và mức hiểu (1–4)')
        note = re.sub(r'\s+', ' ', str(data.get('notes') or '')).strip()[:500]
        detail = (f'trạng thái {status}' + (f', {minutes} phút, mức hiểu {conf}/4' if status != 'skipped' else '')
                  + (f', ghi chú: "{note}"' if note else ''))
        prompt = (f'/checkin {_with_alias(course, key)} {status} {minutes if status != "skipped" else ""}\n\n'
                  f'{WEB_NOTE} Người học check-in buổi {key} từ trang web với đủ thông tin: {detail}. '
                  f'Ghi log.csv và làm tiếp các bước còn lại của skill /checkin.')
        return prompt, None
    raise ValueError('loại lệnh không hỗ trợ')



# ---------- khóa draft / paused: ngày học, ngày thi, lập lịch, khởi động ----------

def course_status(course_id):
    return next((e.get('status', '') for e in registry()['courses'] if e['id'] == course_id), '')


def proposed_path(course):
    return course.dir / 'plan' / 'schedule.proposed.csv'


def plan_rows(path):
    if not path.exists():
        return 0
    with path.open(encoding='utf-8-sig', newline='') as f:
        return sum(1 for _ in csv.DictReader(f))


def set_course_dates(course, data):
    """Ghi start_date / exam_date (+ cờ tạm đặt) vào learner.json (phần cá nhân) của khóa draft hoặc paused."""
    if course_status(course.id) not in ('draft', 'paused'):
        raise ValueError('chỉ đổi ngày trên web cho khóa draft/paused; khóa đang học dùng /khoa ngaythi trong chat')
    s, e = str(data.get('start_date', '')), str(data.get('exam_date', ''))
    for v in (s, e):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', v):
            raise ValueError('ngày phải có dạng yyyy-MM-dd')
    if s >= e:
        raise ValueError('ngày bắt đầu phải trước ngày thi')
    cfg = course.cfg
    changed = (cfg.get('start_date'), cfg.get('exam_date')) != (s, e)
    set_course_state(course.id, start_date=s, exam_date=e, exam_date_tentative=True if data.get('tentative') else None)
    course.cfg = resolve(course.id).cfg
    export_now(course.id)
    return {'start_date': s, 'exam_date': e, 'tentative': bool(data.get('tentative')),
            'replan_needed': changed and plan_rows(course.dir / 'plan' / 'schedule.csv') > 0}


def course_job(course, kind):
    st = course_status(course.id)
    cfg = course.cfg
    alias = (cfg.get('aliases') or [course.id])[0]
    span = f'từ {cfg.get("start_date")} đến ngày thi {cfg.get("exam_date")}'
    if kind == 'plan':
        if st not in ('draft', 'paused'):
            raise ValueError('lập lịch trên web chỉ cho khóa draft/paused; khóa đang học dùng nút 🗓 Replan trên trang khóa')
        prompt = (f'/khoa them {course.id}\n\n{WEB_NOTE} Khóa {course.id} đã dựng khung (status {st}). Chỉ làm bước LẬP LỊCH: '
                  f'gọi agent ccd-coach chế độ replan với course = courses/{course.id}, lịch {span}, không vượt trần phút chung '
                  f'của mọi khóa (learner.json → learner). Coach ghi courses/{course.id}/plan/schedule.proposed.csv. '
                  f'KHÔNG thay schedule.csv, KHÔNG đổi status, KHÔNG replan khóa khác (nếu chồng lịch thì chỉ nêu trong câu trả lời). '
                  f'Trả lời: số buổi, tuần đầu, các mốc mock, rủi ro.')
        return prompt, lambda: (proposed_path(course).exists(), None)
    if st == 'active':
        raise ValueError('khóa đã active')
    has_prop = proposed_path(course).exists()
    if not has_prop and plan_rows(course.dir / 'plan' / 'schedule.csv') == 0:
        raise ValueError('khóa chưa có lịch — bấm “🗓 Lập lịch” trước')
    apply = (f'Người học đã bấm “Áp dụng lịch & khởi động” trên web, tức là ĐÃ XÁC NHẬN lịch đề xuất: sao lưu '
             f'plan/schedule.csv thành plan/schedule.backup-YYYYMMDD.csv (nếu có dữ liệu), thay bằng plan/schedule.proposed.csv, '
             f'xóa file proposed, viết plan/roadmap.md. ' if has_prop else '')
    prompt = (f'/khoa batdau {course.id}\n\n{WEB_NOTE} {apply}Khởi động khóa {course.id} ({span}): đổi status thành active bằng '
              f'`python scripts/learner.py course {course.id} --status active`, chạy status, '
              f'`python scripts/export_schedule_xlsx.py --course {course.id}` và `python scripts/export_notes_html.py --course {course.id}`. '
              f'Không thay lịch của khóa khác. Trả lời: trạng thái, buổi học đầu tiên (alias `{alias}`).')
    return prompt, lambda: (course_status(course.id) == 'active', None)



def active_course_job(course, kind, data):
    """Khóa active: chốt ngày thi (/khoa ngaythi, đổi ngày → coach đề xuất lịch) · áp dụng lịch đề xuất (/tiendo replan)."""
    if course_status(course.id) != 'active':
        raise ValueError('chỉ dùng cho khóa đang active')
    cfg = course.cfg
    if kind == 'examdate':
        day = str(data.get('date', ''))
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
            raise ValueError('ngày thi phải có dạng yyyy-MM-dd')
        if day <= time.strftime('%Y-%m-%d') or day <= str(cfg.get('start_date', '')):
            raise ValueError('ngày thi phải sau hôm nay và sau ngày bắt đầu')
        same = day == cfg.get('exam_date')
        prompt = (f'/khoa ngaythi {course.id} {day}\n\n{WEB_NOTE} Người học chốt ngày thi {day} trên web '
                  f'(ngày hiện là {cfg.get("exam_date")}' + (', đang tạm đặt' if cfg.get('exam_date_tentative') else '') + '). '
                  f'Ghi bằng `python scripts/learner.py course {course.id} --exam-date {day} --confirmed`, chạy status và '
                  f'`python scripts/export_notes_html.py --course {course.id}`. '
                  + ('Ngày không đổi so với lịch nên không cần replan.' if same else
                     f'Ngày thi đổi nên gọi agent ccd-coach chế độ replan (course = courses/{course.id}, ngày hôm nay '
                     f'{time.strftime("%Y-%m-%d")}) để ghi plan/schedule.proposed.csv có dòng exam vào {day}, tính tổng phút '
                     f'mọi khóa. KHÔNG thay schedule.csv — người học sẽ xem và bấm áp dụng trên web.')
                  + ' Trả lời: ngày thi đã chốt, lịch có cần đổi không, tóm tắt thay đổi (nếu có).')

        def check():
            c = resolve(course.id).cfg
            return c.get('exam_date') == day and not c.get('exam_date_tentative'), None
        return prompt, check
    prop = proposed_path(course)
    if not prop.exists():
        raise ValueError('không có lịch đề xuất (plan/schedule.proposed.csv)')
    prompt = (f'/tiendo {course.id} replan\n\n{WEB_NOTE} Người học đã xem lịch đề xuất và bấm “Áp dụng lịch mới” trên web, '
              f'tức là ĐÃ XÁC NHẬN (bước 4 · Áp dụng): sao lưu plan/schedule.csv thành plan/schedule.backup-YYYYMMDD.csv, thay '
              f'bằng nội dung plan/schedule.proposed.csv, xóa file proposed, chạy status, '
              f'`python scripts/export_schedule_xlsx.py --course {course.id}` và `python scripts/export_notes_html.py --course {course.id}`; '
              f'Không commit (dữ liệu cá nhân đã gitignore). KHÔNG gọi coach lập lịch mới. Trả lời: đã áp dụng, số buổi, file sao lưu.')
    return prompt, lambda: (not prop.exists(), None)


def replan_job(course, data):
    """Nút 🗓 Replan trên trang khóa: coach lập lịch bù → plan/schedule.proposed.csv (CHƯA áp dụng).
    Người học xem rồi bấm ✅ Áp dụng lịch mới (applyplan) hoặc ✗ Bỏ đề xuất (discard)."""
    if course_status(course.id) != 'active':
        raise ValueError('replan chỉ dùng cho khóa đang active')
    prop = proposed_path(course)
    before = prop.stat().st_mtime if prop.exists() else None
    note = re.sub(r'\s+', ' ', str(data.get('note') or '')).strip()[:500]
    prompt = (f'/tiendo {course.id} replan\n\n{WEB_NOTE} Người học bấm “🗓 Replan” trên trang khóa. Làm bước replan của skill '
              f'/tiendo đến hết phần coach: gọi agent ccd-coach chế độ replan (course = courses/{course.id}, ngày hôm nay '
              f'{time.strftime("%Y-%m-%d")}), tính tổng phút mọi khóa, ghi plan/schedule.proposed.csv. '
              + (f'Yêu cầu thêm của người học: "{note}". ' if note else '')
              + 'KHÔNG thay schedule.csv, KHÔNG xóa file proposed — người học sẽ xem rồi bấm “Áp dụng lịch mới” hoặc “Bỏ đề xuất” '
              'trên web. Sau đó chạy `python scripts/export_notes_html.py --course ' + course.id + '`. '
              'Trả lời: bảng | Ngày | Trước | Sau | (chỉ các ngày đổi), số buổi, rủi ro còn lại.')
    return prompt, lambda: (prop.exists() and prop.stat().st_mtime != before, None)


LANG_FULL = {'ja': 'tiếng Nhật (日本語)', 'en': 'tiếng Anh (English)', 'vi': 'tiếng Việt'}


def translate_key(data):
    return f"{data.get('target', '')}-{data.get('ref', '')}-{data.get('lang', '')}"


def translate_job(course, data):
    """Nút 🌐 Dịch: Claude dịch một bài học / đề / bộ flashcard sang ngôn ngữ đang chọn trên giao diện."""
    target, ref, lang = str(data.get('target', '')), str(data.get('ref', '')), str(data.get('lang', ''))
    if lang not in UI_LANGS:
        raise ValueError('ngôn ngữ đích không hợp lệ')
    src, _, _ = translation_source(course.dir, target, ref)
    if not src.exists():
        raise ValueError('không có bản gốc để dịch')
    if source_lang(course.languages, target, ref) == lang:
        raise ValueError('bản gốc đã là ngôn ngữ này')
    dst = translation_file(course.dir, target, ref, lang)
    rel = lambda p: p.relative_to(ROOT).as_posix()
    common = (f'{WEB_NOTE} Dịch sang {LANG_FULL[lang]} và ghi vào `{rel(dst)}` (tạo thư mục nếu chưa có). Quy tắc: giữ nguyên '
              f'cấu trúc Markdown (số lượng và cấp heading, bảng, danh sách, link, khối `<details>`); KHÔNG dịch khối code, '
              f'lệnh, tên file, tên tham số, model ID, con số; thuật ngữ kỹ thuật (Claude API, MCP, agent, prompt caching, '
              f'tool use, eval...) giữ tiếng Anh như dev bản xứ vẫn viết. Chỉ ghi đúng file đó, không sửa file nào khác. ')
    if target == 'note':
        prompt = (common + f'File gốc: `{rel(src)}` (bài học). Heading "Phần N" dịch thành "Part N" (en) / "パート N" (ja) / '
                  f'"Phần N" (vi), giữ số N. Sau đó chạy `python scripts/export_notes_html.py --course {course.id}`. '
                  f'Trả lời 1 dòng: đã dịch file nào.')
    elif target == 'exam':
        prompt = (common + f'File gốc: `{rel(src)}` (đề thi, không có đáp án; KHÔNG đọc file *.key.md). Giữ nguyên dòng đầu '
                  f'(`# <id> · ...`), các nhãn `### Câu N`, số câu, thứ tự và chữ cái lựa chọn (`A.` `B.` ...) để dùng chung '
                  f'đáp án. Câu chọn nhiều ghi đúng cụm của ngôn ngữ đích: "2つ選択" (ja) / "Choose two" (en) / "Chọn 2" (vi). '
                  f'Sau đó chạy `python scripts/export_notes_html.py --course {course.id}`. Trả lời 1 dòng: đã dịch đề nào.')
    elif target == 'schedule':
        try:
            done = json.loads(dst.read_text(encoding='utf-8-sig')) if dst.exists() else {}
        except ValueError:
            done = {}
        todo = [s for s in schedule_strings(course.dir) if s not in done]
        if not todo:
            raise ValueError('lịch đã dịch hết')
        work = ROOT / '.cache' / 'i18n' / f'{course.id}-schedule.json'
        work.parent.mkdir(parents=True, exist_ok=True)
        work.write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding='utf-8')
        prompt = (f'{WEB_NOTE} Dịch các chuỗi của lịch học (tiêu đề buổi, nhiệm vụ) sang {LANG_FULL[lang]}. Nguồn: '
                  f'`{rel(work)}` (mảng JSON). Ghi `{rel(dst)}` là object JSON {{"chuỗi gốc": "bản dịch"}}: khóa chép '
                  f'nguyên văn từng ký tự; file đã có thì giữ các mục cũ, thêm mục mới. Giữ nguyên lệnh (`/quiz f ...`), tên '
                  f'file, tên chủ đề / domain tiếng Anh, con số, thuật ngữ kỹ thuật tiếng Anh. Câu ngắn, kiểu nhãn lịch học. '
                  f'Chỉ ghi đúng file đó. Sau đó chạy `python scripts/export_notes_html.py --course {course.id}`. '
                  f'Trả lời 1 dòng: số chuỗi đã dịch.')
    else:
        work = ROOT / '.cache' / 'i18n' / f'{course.id}-flashcards.md'
        work.parent.mkdir(parents=True, exist_ok=True)
        work.write_text(annotate_flashcards(src.read_text(encoding='utf-8-sig')), encoding='utf-8')
        prompt = (common + f'File gốc: `{rel(work)}` (bộ flashcard; mỗi thẻ có dòng `<!-- id:... -->` ngay trước `Q:`). '
                  f'Giữ nguyên các dòng `<!-- id:... -->`, heading `##` / `###` (tên nhóm, KHÔNG dịch), tiền tố `Q:` / `A:`. '
                  f'File đích đã có thì giữ các thẻ đã dịch, chỉ thêm thẻ có id chưa có trong file đích (đặt đúng nhóm). '
                  f'Sau đó chạy `python scripts/export_notes_html.py --course {course.id}`. Trả lời 1 dòng: số thẻ đã dịch thêm.')
    before = dst.stat().st_mtime if dst.exists() else None
    return prompt, lambda: (dst.exists() and dst.stat().st_mtime != before, None)


def set_agenda(course, data):
    """Người học tick agenda của một buổi trên web → progress/agenda.json, xuất lại HTML (nút Check-in hiện khi xong hết)."""
    day = str(data.get('date', ''))
    _need_date(day)
    row = schedule_row(course, day)
    if not row:
        raise ValueError(f'không có buổi học ngày {day} trong lịch')
    n = len(agenda_items(row['tasks']))
    done = data.get('done')
    if not isinstance(done, list) or not all(isinstance(i, int) and 0 <= i < n for i in done):
        raise ValueError('danh sách mục agenda không hợp lệ')
    save_agenda(course.dir, day, done)
    states, complete = agenda_status(course.dir, day, row['tasks'])
    export_now(course.id)
    return {'complete': complete, 'done': sum(map(bool, states)), 'total': len(states)}


def discard_proposed(course):
    prop = proposed_path(course)
    if not prop.exists():
        raise ValueError('không có lịch đề xuất để bỏ')
    with JOB_LOCK:
        if any(j['state'] == 'running' and j['course'] == course.id for j in JOBS.values()):
            raise ValueError('khóa đang có lệnh chạy — đợi xong rồi bỏ đề xuất')
    prop.unlink()
    export_now(course.id)
    return {'discarded': True}


def start_job(course, kind, key, data):
    if kind not in KINDS:
        raise ValueError('loại lệnh không hỗ trợ')
    if kind == 'translate':
        key = translate_key(data)
    prompt, check = build_job(course, kind, str(key), data)
    cmd = claude_cmd()
    if not cmd:
        raise ValueError('không tìm thấy lệnh claude (Claude Code CLI) trên máy')
    with JOB_LOCK:
        busy = next((j for j in JOBS.values() if j['state'] == 'running'), None)
        if busy:
            raise ValueError(f'Claude đang chạy /{busy["kind"]} {busy["key"]} ({busy["course"]}) — đợi xong rồi bấm lại')
        log_dir = ROOT / '.cache' / 'jobs'
        log_dir.mkdir(parents=True, exist_ok=True)
        log = log_dir / f'{course.id}-{kind}-{key}-{time.strftime("%H%M%S")}.log'
        env = {k: v for k, v in os.environ.items() if k not in ('CLAUDECODE', 'CLAUDE_CODE_ENTRYPOINT')}
        env['CCD_WEB_JOB'] = '1'   # learner.py reset từ chối chạy trong job web
        args = cmd + ['-p', prompt, '--permission-mode', 'acceptEdits', '--allowedTools', *ALLOWED_TOOLS,
                      '--disallowedTools', 'AskUserQuestion', 'Bash(python scripts/learner.py reset:*)']
        kw = dict(cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        if os.name == 'nt':
            kw['creationflags'] = 0x08000000   # CREATE_NO_WINDOW
        fh = log.open('wb')
        proc = subprocess.Popen(args, stdout=fh, **kw)
        job = JOBS[(course.id, kind, str(key))] = {
            'course': course.id, 'kind': kind, 'key': str(key), 'state': 'running', 'started': time.time(),
            'log': log.relative_to(ROOT).as_posix(), 'error': None, 'page': None, 'output': ''}
    threading.Thread(target=_watch_job, args=(course, proc, fh, job, log, check), daemon=True).start()
    return {k: v for k, v in job.items()}


def _watch_job(course, proc, fh, job, log, check):
    try:
        code = proc.wait(timeout=JOB_TIMEOUT)
    except subprocess.TimeoutExpired:
        proc.kill()
        code = 'timeout'
    fh.close()
    export_now(course.id)
    output = log.read_bytes().decode('utf-8', errors='replace').strip()[-30000:]
    ok, page = check() if check else (code == 0 and bool(output), None)
    with JOB_LOCK:
        job.update(state='done' if ok else 'failed', page=page, output=output, finished=time.time(),
                   error=None if ok else (f'quá {JOB_TIMEOUT // 60} phút' if code == 'timeout'
                                          else f'claude kết thúc (mã {code}) nhưng chưa thấy kết quả — xem log'))


def course_jobs(course):
    with JOB_LOCK:
        return [{k: v for k, v in j.items()} for (c, _, _), j in JOBS.items() if c == course.id]


class Handler(SimpleHTTPRequestHandler):
    server_version = 'ccd-notes'
    exporter = None
    port = None

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def _json(self, code, obj, cors=False):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        if cors:
            self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def _local_host(self):
        host = (self.headers.get('Host') or '').lower()
        return host in (f'127.0.0.1:{self.port}', f'localhost:{self.port}')

    def do_GET(self):
        if not self._local_host():
            return self._json(403, {'ok': False, 'error': 'host không hợp lệ'})
        path = self.path.split('?', 1)[0]
        lm = re.fullmatch(r'/api/([\w-]+)/job', path)
        if lm:
            try:
                return self._json(200, {'ok': True, 'jobs': course_jobs(resolve(lm.group(1)))})
            except SystemExit as e:
                return self._json(400, {'ok': False, 'error': str(e)})
        if path == '/api/data':
            try:
                return self._json(200, {'ok': True, **data_sync.info()})
            except (RuntimeError, OSError, subprocess.SubprocessError) as e:
                return self._json(500, {'ok': False, 'error': str(e)})
        if path == '/api/git':
            if not is_maintainer():
                return self._json(403, {'ok': False, 'error': git_sync.NOT_MAINTAINER})
            try:
                return self._json(200, {'ok': True, **git_sync.state()})
            except (RuntimeError, OSError, subprocess.SubprocessError) as e:
                return self._json(500, {'ok': False, 'error': str(e)})
        if path == '/api/ping':   # trang mở từ file:// cũng gọi được (CORS) để biết server đang chạy
            return self._json(200, {'app': APP, 'root': str(ROOT), 'port': self.port}, cors=True)
        if path.endswith('.key.md') or path.endswith('.bak'):
            return self._json(403, {'ok': False, 'error': 'không phục vụ file này'})
        return super().do_GET()

    def do_POST(self):
        origin = self.headers.get('Origin')
        allowed = {f'http://127.0.0.1:{self.port}', f'http://localhost:{self.port}'}
        if not self._local_host() or (origin is not None and origin not in allowed):
            return self._json(403, {'ok': False, 'error': 'chỉ nhận yêu cầu từ trang của chính server này'})
        parts = self.path.split('?', 1)[0].strip('/').split('/')
        if parts == ['api', 'shutdown']:
            self._json(200, {'ok': True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        is_git = parts == ['api', 'git']
        is_learner = parts == ['api', 'learner']
        is_data = parts == ['api', 'data']
        is_export = parts == ['api', 'export']
        is_ui = parts == ['api', 'ui']
        if not (is_git or is_learner or is_data or is_export or is_ui) and (len(parts) != 3 or parts[0] != 'api' or parts[2] not in ('self-assessment', 'samples', 'exam', 'job', 'course', 'discard', 'agenda')):
            return self._json(404, {'ok': False, 'error': 'không có API này'})
        if 'application/json' not in (self.headers.get('Content-Type') or ''):
            return self._json(415, {'ok': False, 'error': 'cần Content-Type: application/json'})
        length = int(self.headers.get('Content-Length') or 0)
        if length <= 0 or length > MAX_BODY:
            return self._json(413, {'ok': False, 'error': 'dữ liệu rỗng hoặc quá lớn'})
        try:
            data = json.loads(self.rfile.read(length).decode('utf-8'))
            if is_learner:   # khởi tạo / sửa hồ sơ trên cổng: ghi thẳng file, không chạy Claude
                if not isinstance(data.get('profile'), dict):
                    raise ValueError('thiếu nội dung hồ sơ')
                text = save_profile(data['profile'], write=False)   # kiểm tra hồ sơ, rồi thiết lập, cuối cùng mới ghi
                learner = save_settings(data)
                PROFILE_MD.write_text(text, encoding='utf-8')
                with EXPORT_LOCK:
                    subprocess.run([sys.executable, str(ROOT / 'scripts' / 'export_notes_html.py'), '--portal'], cwd=ROOT,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
                return self._json(200, {'ok': True, 'languages': learner['languages']})
            if is_ui:   # nút 🌐 đổi ngôn ngữ giao diện: lưu lựa chọn, xuất lại i18n.js (mặc định cho trình duyệt khác)
                lang = set_ui_lang(str(data.get('lang', '')))
                threading.Thread(target=export_pages, args=('__portal__',), daemon=True).start()
                return self._json(200, {'ok': True, 'lang': lang})
            if is_export:   # nút 🔄 Cập nhật trang
                return self._json(*export_pages(str(data.get('course') or '')))
            if is_data:   # sao lưu / khôi phục dữ liệu cá nhân qua repo private (scripts/data_sync.py)
                return self._json(*data_action(data))
            if is_git:   # người học bấm Commit trên cổng: chỉ phần dùng chung (theo .gitignore), push khi được chọn
                with GIT_LOCK:
                    try:
                        res = git_sync.commit(str(data.get('message', ''))[:500], bool(data.get('push')))
                    except (RuntimeError, subprocess.SubprocessError) as e:
                        return self._json(409, {'ok': False, 'error': str(e)})
                return self._json(200, {'ok': True, **res})
            try:
                course = resolve(parts[1])
            except SystemExit as e:
                raise ValueError(str(e))
            if parts[2] == 'agenda':
                return self._json(200, {'ok': True, **set_agenda(course, data)})
            if parts[2] == 'discard':
                return self._json(200, {'ok': True, **discard_proposed(course)})
            if parts[2] == 'course':
                return self._json(200, {'ok': True, **set_course_dates(course, data)})
            if parts[2] == 'job':
                return self._json(200, {'ok': True, **start_job(course, str(data.get('kind', '')), data.get('key', ''), data)})
            if parts[2] == 'exam':
                exam_id = str(data.get('id', ''))
                if not re.fullmatch(r'[\w.-]+', exam_id) or exam_id.endswith('.key'):
                    raise ValueError('id đề không hợp lệ')
                if not isinstance(data.get('answers'), dict):
                    raise ValueError('thiếu đáp án')
                with EXPORT_LOCK:   # không chấm hai lần cùng lúc (bấm Nộp hai lần)
                    res = grade(course, exam_id, data['answers'], data.get('guess') or {},
                                int(data.get('seconds') or 0), bool(data.get('retake')))
                export_now(course.id, exam_id)
                return self._json(200, {'ok': True, **res})
            if parts[2] == 'self-assessment':
                res = apply_self_assessment(course, data)
                res['filled'] = dict(res['filled'])
            else:
                res = apply_samples(course, data.get('done') or {})
            self.exporter.schedule(course.id)
            return self._json(200, {'ok': True, **res})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
            return self._json(400, {'ok': False, 'error': str(e)})
        except OSError as e:
            return self._json(500, {'ok': False, 'error': f'không ghi được file: {e}'})


def data_action(data):
    """Chạy scripts/data_sync.py theo nút trên cổng web → (mã HTTP, kết quả)."""
    action, url = str(data.get('action', '')), str(data.get('url', '')).strip()
    if action not in ('check', 'init', 'clone', 'push', 'pull'):
        raise ValueError('hành động không hợp lệ')
    args = [action]
    if action in ('check', 'init', 'clone'):
        if not data_sync.valid_remote(url):
            raise ValueError('URL phải là repo GitHub, dạng https://github.com/<tài-khoản>/<repo>.git')
        args.append(url)
    if action == 'push':
        args += ['-m', 'Sao lưu từ cổng web']
    run = dict(cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace',
               env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'GIT_TERMINAL_PROMPT': '0'})
    with DATA_LOCK:
        try:
            r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'data_sync.py'), *args], timeout=300, **run)
        except subprocess.TimeoutExpired:
            return 504, {'ok': False, 'error': 'quá 5 phút — kiểm tra mạng / đăng nhập GitHub (gh auth login, gh auth setup-git)'}
        out = (r.stdout + r.stderr).strip()
        if r.returncode != 0:
            msg = out.splitlines()[-1].lstrip('✗ ').strip() if out else f'lỗi {r.returncode}'
            if re.search(r'Authentication|could not read Username|terminal prompts disabled|403|Repository not found', out):
                msg += ' — máy chưa đăng nhập GitHub hoặc không có quyền với repo: chạy gh auth login rồi gh auth setup-git'
            return 409, {'ok': False, 'error': msg}
        if action == 'check':
            rep = json.loads(out.splitlines()[-1])
            return 200, {**rep, 'ok': True}
        pulled = bool(re.search(r'kéo về [1-9]', out))
        if action in ('init', 'clone', 'pull') or pulled:   # dữ liệu có thể mới về: tạo file còn thiếu, xuất lại HTML
            subprocess.run([sys.executable, str(ROOT / 'scripts' / 'learner.py'), 'init', '--quiet'], timeout=120, **run)
            with EXPORT_LOCK:
                subprocess.run([sys.executable, str(ROOT / 'scripts' / 'export_notes_html.py')], timeout=600, **run)
    msg = next((l for l in reversed(out.splitlines()) if l.startswith('✓')), out.splitlines()[-1] if out else 'xong')
    return 200, {'ok': True, 'message': msg.lstrip('✓ ').strip(), 'pulled': pulled, **data_sync.info()}


class Server(ThreadingHTTPServer):
    """Giữ cổng độc quyền. Mặc định HTTPServer bật SO_REUSEADDR: trên Windows điều đó cho phép server thứ hai (vd hai bản
    clone repo mở cùng lúc) bind chung cổng 8765 mà không báo lỗi, request đi lạc sang server kia."""
    allow_reuse_address = os.name != 'nt'

    def server_bind(self):
        if os.name == 'nt' and hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def serve():
    for port in PORTS:
        try:
            Handler.port = port
            Handler.exporter = Exporter()
            httpd = Server(('127.0.0.1', port), partial(Handler, directory=str(SERVE_DIR)))
        except OSError:
            continue
        print(f'ccd-notes: http://127.0.0.1:{port}/  (Ctrl+C để dừng)', flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0
    print('ccd-notes: cổng 8765–8769 đều bận.', file=sys.stderr)
    return 1


def spawn_background():
    args = [sys.executable, str(Path(__file__).resolve())]
    kw = dict(cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    if os.name == 'nt':
        kw['creationflags'] = 0x00000200 | 0x08000000   # CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
    else:
        kw['start_new_session'] = True
    subprocess.Popen(args, **kw)
    for _ in range(30):
        time.sleep(0.1)
        port = find_running()
        if port:
            return port
    return None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--ensure', action='store_true', help='bật chạy ngầm nếu chưa chạy')
    ap.add_argument('--stop', action='store_true', help='dừng server đang chạy ngầm')
    ap.add_argument('--url', metavar='KHÓA', help='in địa chỉ các trang của khóa')
    a = ap.parse_args()

    if a.stop:
        port = find_running()
        if not port:
            print('ccd-notes: không có server nào đang chạy.')
            return 0
        req = urllib.request.Request(f'http://127.0.0.1:{port}/api/shutdown', data=b'{}', method='POST',
                                     headers={'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=2).read()
        print(f'ccd-notes: đã dừng server ở cổng {port}.')
        return 0
    if a.ensure or a.url:
        port = find_running() or spawn_background()
        if not port:
            print('ccd-notes: không bật được server lưu trang HTML.', file=sys.stderr)
            return 1
        if a.url:
            c = resolve(a.url)
            rel = (c.dir / 'notes' / 'html').relative_to(SERVE_DIR).as_posix()
            for name in ('self-assessment.html', 'samples.html', 'index.html'):
                print(f'http://127.0.0.1:{port}/{rel}/{name}')
        else:
            print(f'Chế độ lưu trang HTML: http://127.0.0.1:{port}/ (tự lưu điểm tự đánh giá và câu mẫu vào notes/).')
        return 0
    return serve()


if __name__ == '__main__':
    sys.exit(main())
