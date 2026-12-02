"""Chọn khóa học cho các script Python.

    from courselib import ROOT, add_course_arg, selected_courses, resolve

Dữ liệu chia hai lớp:
- `courses.json` (có trong git): danh mục khóa (`id`, `dir`, `order`) + `learner_defaults` (quỹ phút, ngôn ngữ mặc định).
- `learner.json` (cá nhân, .gitignore): `learner` (quỹ phút, giờ nhắc, ràng buộc ngày, `languages`) và `courses.<id>`
  (`status`, `start_date`, `exam_date`, `exam_date_tentative`, `languages` riêng của khóa). Thiếu file → mọi khóa `draft`.
- `learner.md` (cá nhân, .gitignore): hồ sơ người học viết tự do, CLAUDE.md import vào mọi phiên.

Mỗi khóa là một Course(id, dir, cfg): dir là thư mục courses/<id>/, cfg là course.json đã ghép thêm phần cá nhân
(`start_date`, `exam_date`, `exam_date_tentative`, `languages`), nên code cũ đọc cfg['exam_date'] vẫn chạy.
"""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / 'courses.json'
LEARNER_JSON = ROOT / 'learner.json'
PROFILE_MD = ROOT / 'learner.md'

STATE_KEYS = ('start_date', 'exam_date', 'exam_date_tentative')
LANG_KEYS = ('lesson', 'quiz', 'flashcard')
LANG_NAMES = {'vi': 'tiếng Việt', 'ja': 'tiếng Nhật', 'en': 'tiếng Anh'}
DEFAULT_LANGUAGES = {'lesson': 'vi', 'quiz': 'en', 'flashcard': 'vi'}
DEFAULT_LEARNER = {
    'timezone': 'Asia/Tokyo', 'weekday_minutes': 45, 'weekend_minutes': 90,
    'weekday_cap': 75, 'weekend_cap': 135, 'reminder_time': '21:00',
    'constraints': [], 'languages': DEFAULT_LANGUAGES,
}


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


@dataclass
class Course:
    id: str
    dir: Path
    cfg: dict
    status: str
    order: int

    @property
    def short(self) -> str:
        return self.cfg.get('exam_short', self.id.upper())

    @property
    def languages(self) -> dict:
        return self.cfg.get('languages', DEFAULT_LANGUAGES)


def catalog() -> dict:
    return _read_json(CATALOG)


def learner_state() -> dict:
    """Nội dung learner.json (rỗng nếu chưa khởi tạo)."""
    return _read_json(LEARNER_JSON)


def save_learner_state(state: dict) -> None:
    _write_json(LEARNER_JSON, state)


def registry() -> dict:
    """Danh mục khóa đã ghép phần cá nhân: {'learner': {...}, 'courses': [{id, dir, order, status, ...}]}.
    Vẫn đọc được courses.json kiểu cũ (có `learner` và `status` ngay trong file)."""
    cat, st = catalog(), learner_state()
    learner = {**DEFAULT_LEARNER, **cat.get('learner_defaults', {}), **cat.get('learner', {}), **st.get('learner', {})}
    learner['languages'] = {**DEFAULT_LANGUAGES, **cat.get('learner_defaults', {}).get('languages', {}),
                            **st.get('learner', {}).get('languages', {})}
    courses = []
    for e in cat.get('courses', []):
        s = st.get('courses', {}).get(e['id'], {})
        courses.append({**e, **s, 'status': s.get('status') or e.get('status') or 'draft'})
    return {'learner': learner, 'courses': courses}


def is_maintainer() -> bool:
    """True nếu máy này là của người duy trì repo (learner.json → learner.maintainer = true): được commit / push từ web.
    Người dùng khác chỉ git pull; cờ này không bao giờ nằm trong courses.json (git)."""
    return bool(learner_state().get('learner', {}).get('maintainer'))


def course_languages(course_id: str, reg: dict | None = None) -> dict:
    reg = reg or registry()
    entry = next((e for e in reg['courses'] if e['id'] == course_id), {})
    return {**reg['learner']['languages'], **(entry.get('languages') or {})}


def all_courses(active_only: bool = False) -> list[Course]:
    reg = registry()
    out = []
    for e in sorted(reg['courses'], key=lambda e: int(e.get('order', 99))):
        if active_only and e.get('status') != 'active':
            continue
        d = ROOT / e['dir']
        cfg_path = d / 'course.json'
        if not cfg_path.exists():
            continue
        cfg = json.loads(cfg_path.read_text(encoding='utf-8-sig'))
        for k in STATE_KEYS:  # phần cá nhân trong learner.json đè lên course.json (course.json mới không còn các khóa này)
            if k in e:
                cfg[k] = e[k]
        cfg['languages'] = course_languages(e['id'], reg)
        out.append(Course(e['id'], d, cfg, e.get('status', ''), int(e.get('order', 99))))
    return out


def resolve(key: str) -> Course:
    k = key.strip().lower()
    for c in all_courses():
        if k == c.id or k in [a.lower() for a in c.cfg.get('aliases', [])]:
            return c
    raise SystemExit(f'Không tìm thấy khóa "{key}". Các khóa: ' + ', '.join(c.id for c in all_courses()))


def add_course_arg(parser) -> None:
    parser.add_argument('--course', '-c', action='append',
                        help='id hoặc alias của khóa (lặp lại được); mặc định: mọi khóa đang active')


def selected_courses(args) -> list[Course]:
    if getattr(args, 'course', None):
        return [resolve(k) for k in args.course]
    return all_courses(active_only=True)


# ---------- ghi phần cá nhân (learner.json) ----------

def set_course_state(course_id: str, **fields) -> dict:
    """Ghi status / start_date / exam_date / exam_date_tentative / languages của một khóa vào learner.json.
    Giá trị None → xóa khóa đó khỏi learner.json."""
    st = learner_state() or init_learner_state()
    entry = st.setdefault('courses', {}).setdefault(course_id, {})
    for k, v in fields.items():
        if v is None:
            entry.pop(k, None)
        else:
            entry[k] = v
    save_learner_state(st)
    return entry


def init_learner_state() -> dict:
    """learner.json mặc định (chưa onboarding): quỹ phút và ngôn ngữ lấy từ courses.json → learner_defaults."""
    cat = catalog()
    learner = {**DEFAULT_LEARNER, **cat.get('learner_defaults', {})}
    learner['languages'] = {**DEFAULT_LANGUAGES, **cat.get('learner_defaults', {}).get('languages', {})}
    return {'_doc': 'Dữ liệu cá nhân (không đưa lên git). Sửa bằng /hoso hoặc python scripts/learner.py.',
            'learner': learner, 'courses': {}}


# ---------- file cá nhân của một khóa (tạo khi thiếu, không ghi đè) ----------

def _write_new(path: Path, text: str, log) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    log(f'  tạo {path.relative_to(ROOT).as_posix()}')


def guide_skills(cdir: Path, cfg: dict) -> list[tuple[str, str]]:
    """[(mã domain, tên skill)] từ exam-guide.md mục 5 (### Domain N: Tên (w%) · **Skill** — mô tả)."""
    path = cdir / cfg.get('exam_guide', 'exam-guide.md')
    if not path.exists():
        return []
    text = path.read_text(encoding='utf-8-sig')
    m = re.search(r'(?ms)^## 5\..*?(?=^## 6\.|\Z)', text)
    by_name = {v.get('name', '').lower(): k for k, v in cfg.get('sections', {}).items()}
    by_no = {int(v['no']): k for k, v in cfg.get('sections', {}).items() if v.get('no')}
    out, code = [], ''
    for line in (m.group(0) if m else '').splitlines():
        d = re.match(r'###\s*Domain\s*(\d+)\s*:\s*(.+?)\s*\(\d+%\)', line)
        if d:
            code = by_name.get(d.group(2).strip().lower()) or by_no.get(int(d.group(1)), '')
            continue
        s = re.match(r'\*\*(.+?)\*\*\s*[—–-]\s*', line.strip())
        if s and code:
            out.append((code, s.group(1).strip()))
    return out


def self_assessment_template(cdir: Path, cfg: dict) -> str:
    short = cfg.get('exam_short', cdir.name.upper())
    weights = cfg.get('section_weights', {})
    rows = guide_skills(cdir, cfg) or [(sec, topic) for topic, sec in cfg.get('topics', [])]
    lines, seen = [], set()
    for code, skill in rows:
        cell = f'{code} {weights[code]}%' if code not in seen and code in weights else code
        seen.add(code)
        lines.append(f'| {cell} | {skill} |  |  |  |')
    return (f'# Tự đánh giá theo Exam Guide {short} (mục 5)\n\n'
            'Chấm 1–5 cho từng skill: 1 = chưa nghe tới, 3 = hiểu nhưng chưa làm, 5 = đã làm thành thạo trong dự án thật.\n\n'
            'Chấm lần 1 khi khởi động khóa, lần 2 trước mock cuối.\n\n'
            '| Domain | Skill | Lần 1 | Lần 2 | Ghi chú |\n|---|---|---|---|---|\n' + '\n'.join(lines) + '\n')


def ensure_course_files(cdir: Path, cfg: dict | None = None, log=print) -> None:
    """Tạo các file cá nhân còn thiếu của một khóa ở trạng thái khởi tạo (lịch rỗng, chưa có điểm, chưa có bài)."""
    cfg = cfg or _read_json(cdir / 'course.json')
    short = cfg.get('exam_short', cdir.name.upper())
    groups = cfg.get('flashcard_groups', [])
    _write_new(cdir / 'plan' / 'schedule.csv', 'date,dow,week,type,section,topic,title,tasks,minutes,questions,target\n', log)
    _write_new(cdir / 'plan' / 'roadmap.md', f'# Lộ trình {short}\n\n(chưa lập — /khoa batdau {cfg.get("id", cdir.name)} hoặc 🗓 Lập lịch trên cổng web)\n', log)
    _write_new(cdir / 'progress' / 'log.csv', 'date,status,minutes,completed_tasks,confidence,notes\n', log)
    _write_new(cdir / 'progress' / 'scores.csv', 'date,type,id,topics,score_pct,correct,total,difficulty,weak_topics\n', log)
    stats = cdir / 'progress' / 'topic-stats.csv'
    if not stats.exists():
        stats.parent.mkdir(parents=True, exist_ok=True)
        with stats.open('w', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            w.writerow(['topic', 'section', 'attempted', 'correct', 'accuracy_pct', 'last_date'])
            for topic, sec in cfg.get('topics', []):
                w.writerow([topic, sec, 0, 0, '', ''])
        log(f'  tạo {stats.relative_to(ROOT).as_posix()}')
    _write_new(cdir / 'notes' / 'traps.md', f'# Sổ bẫy đã mắc — {short}\n\nMỗi lần làm sai vì bẫy, ghi 1 dòng: ngày, đề/câu, bẫy, quy tắc đúng.\n\n'
               '| Ngày | Đề · câu | Bẫy | Quy tắc đúng |\n|---|---|---|---|\n', log)
    _write_new(cdir / 'notes' / 'release-updates.md', f'# Tính năng beta, preview, hoặc mới hơn Exam Guide {short}\n\n'
               'Không ra đề có đáp án duy nhất đúng phụ thuộc vào các mục này. Kiểm tra lại docs chính thức trước khi đưa vào note.\n\n'
               '| Tính năng | Trạng thái (ngày tra) | Nguyên tắc vẫn thi | Chủ đề |\n|---|---|---|---|\n', log)
    _write_new(cdir / 'notes' / 'self-assessment.md', self_assessment_template(cdir, cfg), log)
    _write_new(cdir / 'flashcards' / 'flashcards.md', f'# Flashcard Revision Pack — {short}\n\nTổng: 0 thẻ · Mục tiêu: ≥ 120 thẻ, mỗi nhóm ≥ 6 thẻ\n\n'
               + (f'Nhóm: {" · ".join(groups)}\n\n' if groups else '') + ''.join(f'## {g}\n\n' for g in groups), log)
    for sub in ('exams', 'reports'):
        (cdir / sub).mkdir(parents=True, exist_ok=True)
