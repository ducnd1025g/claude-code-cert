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
import io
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


# ---------- hồ sơ người học (learner.md) và thiết lập (learner.json) — dùng cho /hoso và trang web ----------

PROFILE_SECTIONS = [
    ('nen_tang', 'Nền tảng', 'nghề, số năm kinh nghiệm, công nghệ chính; đã dùng Claude / Claude Code / Claude API / MCP tới đâu'),
    ('manh_yeu', 'Điểm mạnh / điểm yếu', 'phần đã vững, phần còn mơ hồ'),
    ('lich', 'Lịch và ràng buộc', 'giờ học được trong ngày, tuần bận, ngày nghỉ sắp tới'),
    ('muc_tieu', 'Mục tiêu', 'chứng chỉ, thứ tự, ngày thi dự kiến, mục tiêu điểm'),
    ('ghi_chu', 'Ghi chú cho tutor / examiner', 'cách giải thích ưa thích, ví dụ nên liên hệ (vd so sánh với công nghệ quen thuộc)'),
]
SUPPORTED_LANGS = ('vi', 'ja', 'en')
TIME_RE = re.compile(r'([01]\d|2[0-3]):[0-5]\d')
TZ_RE = re.compile(r'[A-Za-z][A-Za-z0-9_+\-]*(/[A-Za-z0-9_+\-]+){0,2}')


def read_profile() -> dict:
    """{key: nội dung} của từng mục trong learner.md (mục lạ gom vào ghi_chu)."""
    out = {k: '' for k, _, _ in PROFILE_SECTIONS}
    if not PROFILE_MD.exists():
        return out
    by_title = {t.lower(): k for k, t, _ in PROFILE_SECTIONS}
    cur, extra = None, []
    for line in PROFILE_MD.read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('## '):
            cur = by_title.get(line[3:].strip().lower())
            if cur is None:
                extra.append(line)
            continue
        if line.startswith('# '):
            continue
        if cur:
            out[cur] += line + '\n'
        elif extra:
            extra.append(line)
    out = {k: v.strip() for k, v in out.items()}
    if extra:
        out['ghi_chu'] = (out['ghi_chu'] + '\n\n' + '\n'.join(extra)).strip()
    return out


def save_profile(sections: dict, write: bool = True) -> str:
    """Kiểm tra và (nếu write) ghi learner.md; trả về nội dung. write=False: chỉ kiểm tra, để ghi sau khi mọi thứ hợp lệ."""
    parts = ['# Hồ sơ người học', '']
    for key, title, _ in PROFILE_SECTIONS:
        text = str(sections.get(key, '') or '').strip()
        if len(text) > 4000:
            raise ValueError(f'mục "{title}" quá dài (tối đa 4000 ký tự)')
        parts += [f'## {title}', text or '-', '']
    if not any(str(sections.get(k, '') or '').strip() for k, _, _ in PROFILE_SECTIONS):
        raise ValueError('hãy mô tả ít nhất một mục của hồ sơ')
    text = '\n'.join(parts).rstrip() + '\n'
    if write:
        PROFILE_MD.write_text(text, encoding='utf-8')
    return text


def save_settings(data: dict) -> dict:
    """Ghi ngôn ngữ, quỹ phút, trần, giờ nhắc, múi giờ vào learner.json (kiểm tra giá trị). Trả về learner đã ghép."""
    st = learner_state() or init_learner_state()
    L = st.setdefault('learner', {})
    langs = data.get('languages') or {}
    for k in LANG_KEYS:
        if k in langs:
            if langs[k] not in SUPPORTED_LANGS:
                raise ValueError(f'ngôn ngữ {k} không hợp lệ: {langs[k]}')
            L.setdefault('languages', {})[k] = langs[k]
    for k in ('weekday_minutes', 'weekend_minutes', 'weekday_cap', 'weekend_cap'):
        if data.get(k) not in (None, ''):
            v = int(data[k])
            if not 0 <= v <= 600:
                raise ValueError(f'{k} phải trong 0–600 phút')
            L[k] = v
    merged = {**DEFAULT_LEARNER, **L}
    if merged['weekday_cap'] < merged['weekday_minutes'] or merged['weekend_cap'] < merged['weekend_minutes']:
        raise ValueError('trần phút phải ≥ quỹ phút thường lệ')
    if data.get('reminder_time'):
        if not TIME_RE.fullmatch(str(data['reminder_time'])):
            raise ValueError('giờ nhắc phải có dạng HH:MM')
        L['reminder_time'] = str(data['reminder_time'])
    if data.get('timezone'):
        if not TZ_RE.fullmatch(str(data['timezone'])):
            raise ValueError('múi giờ không hợp lệ (vd Asia/Tokyo, Asia/Ho_Chi_Minh)')
        L['timezone'] = str(data['timezone'])
    save_learner_state(st)
    return registry()['learner']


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


def course_templates(cdir: Path, cfg: dict | None = None) -> dict[str, str]:
    """Nội dung các file cá nhân ở trạng thái khởi tạo của một khóa: {đường dẫn tương đối trong thư mục khóa: nội dung}."""
    cfg = cfg or _read_json(cdir / 'course.json')
    short = cfg.get('exam_short', cdir.name.upper())
    groups = cfg.get('flashcard_groups', [])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['topic', 'section', 'attempted', 'correct', 'accuracy_pct', 'last_date'])
    for topic, sec in cfg.get('topics', []):
        w.writerow([topic, sec, 0, 0, '', ''])
    return {
        'plan/schedule.csv': 'date,dow,week,type,section,topic,title,tasks,minutes,questions,target\n',
        'plan/roadmap.md': f'# Lộ trình {short}\n\n(chưa lập — /khoa batdau {cfg.get("id", cdir.name)} hoặc 🗓 Lập lịch trên cổng web)\n',
        'progress/log.csv': 'date,status,minutes,completed_tasks,confidence,notes\n',
        'progress/scores.csv': 'date,type,id,topics,score_pct,correct,total,difficulty,weak_topics\n',
        'progress/topic-stats.csv': buf.getvalue(),
        'notes/traps.md': f'# Sổ bẫy đã mắc — {short}\n\nMỗi lần làm sai vì bẫy, ghi 1 dòng: ngày, đề/câu, bẫy, quy tắc đúng.\n\n'
                          '| Ngày | Đề · câu | Bẫy | Quy tắc đúng |\n|---|---|---|---|\n',
        'notes/release-updates.md': f'# Tính năng beta, preview, hoặc mới hơn Exam Guide {short}\n\n'
                                    'Không ra đề có đáp án duy nhất đúng phụ thuộc vào các mục này. Kiểm tra lại docs chính thức trước khi đưa vào note.\n\n'
                                    '| Tính năng | Trạng thái (ngày tra) | Nguyên tắc vẫn thi | Chủ đề |\n|---|---|---|---|\n',
        'notes/self-assessment.md': self_assessment_template(cdir, cfg),
        'flashcards/flashcards.md': f'# Flashcard Revision Pack — {short}\n\nTổng: 0 thẻ · Mục tiêu: ≥ 120 thẻ, mỗi nhóm ≥ 6 thẻ\n\n'
                                    + (f'Nhóm: {" · ".join(groups)}\n\n' if groups else '') + ''.join(f'## {g}\n\n' for g in groups),
    }


def blank_templates() -> dict[str, str]:
    """File cá nhân mà hook / learner.py init tạo sẵn (chưa có dữ liệu thật): {đường dẫn từ gốc repo: nội dung}.
    data_sync dùng để nhận ra file "trống" trên máy — file trống không được coi là dữ liệu khi đồng bộ."""
    out = {'learner.json': json.dumps(init_learner_state(), ensure_ascii=False, indent=2) + '\n'}
    for e in catalog().get('courses', []):
        d = ROOT / e['dir']
        if (d / 'course.json').exists():
            out.update({f'{e["dir"]}/{rel}': text for rel, text in course_templates(d).items()})
    return out


def ensure_course_files(cdir: Path, cfg: dict | None = None, log=print) -> None:
    """Tạo các file cá nhân còn thiếu của một khóa ở trạng thái khởi tạo (lịch rỗng, chưa có điểm, chưa có bài)."""
    for rel, text in course_templates(cdir, cfg).items():
        path = cdir / rel
        if rel.endswith('.csv') and not path.exists():   # csv.writer: giữ nguyên dòng như file csv thường
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8', newline='')
            log(f'  tạo {path.relative_to(ROOT).as_posix()}')
        else:
            _write_new(path, text, log)
    for sub in ('exams', 'reports'):
        (cdir / sub).mkdir(parents=True, exist_ok=True)


# ---------- agenda của buổi học (cột tasks trong schedule.csv) ----------
# Mỗi mục agenda là một ý cấp 1 của tasks ("/hoc X phần N: a; b" → mục "/hoc X phần N" có ý con a, b).
# Người học tick trên web → progress/agenda.json {ngày: [chỉ số mục đã xong]}; mục /quiz, /mock tự xong khi ngày đó có điểm.
# Nút ✅ Check-in trên web chỉ hiện khi mọi mục đã xong.

def split_tasks(s):
    parts, buf, depth = [], '', 0
    for c in s:
        if c == '(':
            depth += 1
        elif c == ')' and depth:
            depth -= 1
        if c == ';' and depth == 0:
            parts.append(buf.strip())
            buf = ''
            continue
        buf += c
    parts.append(buf.strip())
    return [p for p in parts if p]


def agenda_items(tasks):
    """→ [(mục, [ý con])] (chuỗi gốc, chưa escape)."""
    items, sub = [], None
    for item in split_tasks(tasks or ''):
        is_cmd, i = item.startswith('/'), item.find(': ')
        if is_cmd and i > 0:
            sub = [item[i + 2:]]
            items.append((item[:i], sub))
        elif sub is not None and not is_cmd and i < 0:
            sub.append(item)
        else:
            items.append((item, None))
            sub = None
    return items


def agenda_path(cdir):
    return Path(cdir) / 'progress' / 'agenda.json'


def load_agenda(cdir):
    try:
        data = json.loads(agenda_path(cdir).read_text(encoding='utf-8-sig'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# Đề thuộc buổi nào: progress/exam-days.json {id đề: ngày buổi học} — server ghi khi job ra đề của một buổi xong
# (vd đề tạo từ nút 📝 Tạo quiz của bài 03/12 nhưng ra ngày 02/12). Không có trong file → ngày của thư mục đề.

def load_exam_days(cdir):
    try:
        data = json.loads((Path(cdir) / 'progress' / 'exam-days.json').read_text(encoding='utf-8-sig'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_exam_day(cdir, exam_id, day):
    data = load_exam_days(cdir)
    data[exam_id] = day
    path = Path(cdir) / 'progress' / 'exam-days.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(sorted(data.items())), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def exam_day(exam_id, folder, mapping):
    return mapping.get(exam_id) or f'{folder[:4]}-{folder[4:6]}-{folder[6:8]}'


def exam_done_days(cdir):
    """Ngày đã có kết quả đề: ngày trong scores.csv + ngày buổi học của các đề đã có <id>.result*.md."""
    days = set()
    path = Path(cdir) / 'progress' / 'scores.csv'
    if path.exists():
        with path.open(encoding='utf-8-sig', newline='') as f:
            days = {r.get('date', '') for r in csv.DictReader(f)}
    mapping = load_exam_days(cdir)
    for res in (Path(cdir) / 'exams').glob('*/*.result*.md'):
        m = re.match(r'(.+?)\.result(-\d+)?\.md$', res.name)
        if m:
            days.add(exam_day(m.group(1), res.parent.name, mapping))
    return days


def agenda_status(cdir, day, tasks, ticks=None, score_days=None):
    """→ (danh sách trạng thái từng mục: 'done' | 'auto' | '', đã xong hết?)."""
    if ticks is None:
        ticks = load_agenda(cdir)
    if score_days is None:
        score_days = exam_done_days(cdir)
    manual = set(ticks.get(day, []))
    states = []
    for i, (head, _) in enumerate(agenda_items(tasks)):
        if re.match(r'/(quiz|mock)\b', head) and day in score_days:
            states.append('auto')
        else:
            states.append('done' if i in manual else '')
    return states, all(states)


def save_agenda(cdir, day, done):
    data = load_agenda(cdir)
    if done:
        data[day] = sorted(set(done))
    else:
        data.pop(day, None)
    path = agenda_path(cdir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(sorted(data.items())), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
