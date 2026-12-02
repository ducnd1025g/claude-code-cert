"""Dựng khung một khóa học mới trong courses/<id>/ và thêm vào danh mục courses.json.

    python scripts/new_course.py <id> --name "Claude Certified Architect – Professional (CCAR-P)" --short CCAR-P \
        [--exam-date 2027-04-10 --start-date 2027-03-01] [--aliases a,arch] [--order 3]
    python scripts/new_course.py <id> --sync-topics     # tạo lại progress/topic-stats.csv từ course.json → topics

Script chỉ tạo khung; domain, chủ đề, Exam Guide, COURSE.md và lịch được điền bởi skill /khoa (Claude).
Không ghi đè file đã có. Phần dùng chung (course.json, COURSE.md, exam-guide.md) đưa lên git; PDF Exam Guide chỉ ghi link Skilljar (exam_guide_url). Ngày thi, ngày bắt đầu
và trạng thái là dữ liệu cá nhân, ghi vào learner.json. Khóa mới ở trạng thái "draft" (không hiện trong status, nhắc học)
cho tới khi /khoa batdau. Ngôn ngữ bài học / đề / flashcard lấy từ learner.json (/hoso ngonngu), không ghi trong course.json.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from courselib import ROOT, catalog, ensure_course_files, set_course_state


def write_new(path: Path, text: str):
    if path.exists():
        print(f'  giữ nguyên {path.relative_to(ROOT)} (đã có)')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    print(f'  tạo {path.relative_to(ROOT)}')


def sync_topics(cdir: Path):
    cfg = json.loads((cdir / 'course.json').read_text(encoding='utf-8-sig'))
    path = cdir / 'progress' / 'topic-stats.csv'
    path.parent.mkdir(parents=True, exist_ok=True)
    old = {}
    if path.exists():
        old = {r['topic']: r for r in csv.DictReader(path.open(encoding='utf-8-sig'))}
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['topic', 'section', 'attempted', 'correct', 'accuracy_pct', 'last_date'])
        for topic, sec in cfg.get('topics', []):
            r = old.get(topic, {})
            w.writerow([topic, sec, r.get('attempted', 0), r.get('correct', 0), r.get('accuracy_pct', ''), r.get('last_date', '')])
    print(f'  topic-stats.csv: {len(cfg.get("topics", []))} chủ đề')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('id', help='id khóa, chữ thường, vd ccar-p')
    ap.add_argument('--name')
    ap.add_argument('--short')
    ap.add_argument('--exam-date')
    ap.add_argument('--start-date')
    ap.add_argument('--aliases', default='')
    ap.add_argument('--order', type=int)
    ap.add_argument('--sync-topics', action='store_true')
    a = ap.parse_args()

    cid = a.id.strip().lower()
    cdir = ROOT / 'courses' / cid
    if a.sync_topics:
        sync_topics(cdir)
        return
    missing = [k for k in ('name', 'short') if not getattr(a, k)]
    if missing:
        ap.error('thiếu: ' + ', '.join('--' + m.replace('_', '-') for m in missing))

    reg_path = ROOT / 'courses.json'
    reg = catalog()
    if any(c['id'] == cid for c in reg['courses']):
        print(f'Khóa {cid} đã có trong courses.json — chỉ bổ sung file còn thiếu.')
    short = a.short.strip()
    cfg = {
        'id': cid, 'aliases': [x.strip() for x in a.aliases.split(',') if x.strip()],
        'exam_name': a.name, 'exam_short': short, 'xlsx': f'Lich-hoc-{short.replace("-", "")}.xlsx',
        'flashcard_groups': [], 'exam_guide': 'exam-guide.md', 'exam_guide_url': '',
        'exam_format': {'scored_questions': None, 'unscored_questions': None, 'total_questions': None,
                        'time_minutes': None, 'pass_scaled': None, 'pass_score_pct': 72,
                        'item_format': '', 'release': '', 'fee': '', 'validity_months': None,
                        'official_language': 'en', 'verified': False, 'verified_date': '', 'source': ''},
        'sections': {}, 'section_weights': {}, 'topics': [], 'target_mock_pct': 80,
    }
    print(f'Dựng khung khóa {cid} trong courses/{cid}/')
    write_new(cdir / 'course.json', json.dumps(cfg, ensure_ascii=False, indent=2) + '\n')
    write_new(cdir / 'COURSE.md', f'''# Khóa {short} · {a.name}

Quy tắc riêng của khóa này. Quy tắc chung nằm ở `CLAUDE.md` gốc. Mọi đường dẫn dưới đây tính từ thư mục khóa `courses/{cid}/`.

- Exam Guide chính thức: `exam-guide.md` (PDF gốc trên Skilljar: `course.json` → `exam_guide_url`). **Chưa xác minh** — `/khoa them` điền phần này.
- Ngày thi, ngày bắt đầu và ngôn ngữ học là dữ liệu cá nhân (`learner.json`), không ghi trong file này.

## Thông tin đề thi

(số câu, thời gian, điểm đậu, dạng câu hỏi, ngôn ngữ đề chính thức)

## Domain và chủ đề chuẩn

| Mã | Domain | Trọng số | Chủ đề |
|---|---|---|---|

## Ghi chú cho `ccd-tutor`

(phần dễ sai với chứng chỉ này, liên hệ khóa khác; điểm mạnh/yếu riêng của người học nằm trong `learner.md`)

## Quy tắc ra đề (`ccd-examiner`)

- Phân bổ câu theo trọng số (20 câu / 60 câu): (điền)

## Lịch và mock

(mốc mock theo tỉ lệ thời gian khóa học, target tăng dần — không ghi ngày cụ thể)
''')
    write_new(cdir / 'exam-guide.md', f'# {a.name} · Exam Guide\n\n(Chép từ nguồn chính thức; ghi version, ngày hiệu lực, URL và ngày tra.)\n')
    ensure_course_files(cdir, cfg, print)
    (cdir / 'docs').mkdir(exist_ok=True)

    if not any(c['id'] == cid for c in reg['courses']):
        order = a.order or (max((c.get('order', 0) for c in reg['courses']), default=0) + 1)
        reg['courses'].append({'id': cid, 'dir': f'courses/{cid}', 'order': order})
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'  thêm {cid} vào danh mục courses.json (order {order})')
    state = {k: v for k, v in (('start_date', a.start_date), ('exam_date', a.exam_date)) if v}
    if state:
        set_course_state(cid, status='draft', exam_date_tentative=True, **state)
        print(f'  ghi vào learner.json: {state} (ngày thi tạm đặt, status draft)')


if __name__ == '__main__':
    main()
