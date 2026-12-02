"""Xuất kế hoạch ôn thi của từng khóa ra Excel: courses/<id>/<course.json → xlsx>, vd courses/ccdv-p/Lich-hoc-CCDVP.xlsx.

Nguồn (trong thư mục khóa): plan/schedule.csv, course.json, progress/log.csv, progress/scores.csv.
File Excel chỉ để xem — chạy lại script sau mỗi /checkin hoặc replan để cập nhật:
    python scripts/export_schedule_xlsx.py                  # mọi khóa đang active
    python scripts/export_schedule_xlsx.py --course ccdv-p  # một khóa
"""
import argparse
import csv
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from courselib import add_course_arg, selected_courses

COURSE_DIR = None  # thư mục khóa đang xuất (gán trong main)
COURSE_CFG = {}    # course.json đã ghép ngày thi / ngày bắt đầu từ learner.json

TYPE_LABELS = {
    'setup': 'Khởi động', 'study': 'Học', 'practice': 'Luyện tập', 'quiz': 'Quiz',
    'mock': 'Mock', 'review': 'Ôn tập', 'final': 'Nước rút', 'exam': 'THI', 'rest': 'Nghỉ',
}
STATUS_LABELS = {'done': 'Hoàn thành', 'partial': 'Một phần', 'skipped': 'Bỏ buổi'}

FONT = 'Arial'
THIN = Side(style='thin', color='BFBFBF')
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill('solid', fgColor='1F4E78')
FILLS = {
    'mock': PatternFill('solid', fgColor='FCE4D6'),
    'final': PatternFill('solid', fgColor='E4DFEC'),
    'exam': PatternFill('solid', fgColor='C00000'),
    'weekend': PatternFill('solid', fgColor='DDEBF7'),
}


def font(**kw):
    return Font(name=FONT, size=kw.pop('size', 10), **kw)


def is_full(tasks):
    """Dòng full mock: '/mock full' hoặc có tiền tố khóa, vd '/mock f full'."""
    return re.search(r'/mock (?:\S+ )?full', tasks) is not None


def read_csv(rel):
    path = COURSE_DIR / rel
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def to_date(s):
    return datetime.strptime(s, '%Y-%m-%d').date()


def score_for(row, full_index, scores):
    """Điểm (phân số) của buổi: mock theo id, full mock theo thứ tự, còn lại theo ngày."""
    ok = [s for s in scores if s['type'] != 'retake']
    if row['type'] == 'mock':
        m = re.search(r'/mock (?:\S+ )?(\d)', row['tasks'])
        hits = [s for s in ok if m and s['id'] == f'mock-{m.group(1)}']
    elif is_full(row['tasks']):
        hits = [s for s in ok if s['id'] == f'full-{full_index}']
    else:
        hits = [s for s in ok if s['date'] == row['date'] and s['type'] not in ('mock', 'full')]
    return float(hits[-1]['score_pct']) / 100 if hits else None


def header(ws, row, titles, widths=None):
    for i, title in enumerate(titles, start=1):
        c = ws.cell(row=row, column=i, value=title)
        c.font = font(bold=True, color='FFFFFF')
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        c.border = BORDER
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w


def build():
    cfg = COURSE_CFG
    plan = read_csv('plan/schedule.csv')
    logs = {r['date']: r for r in read_csv('progress/log.csv')}
    scores = read_csv('progress/scores.csv')

    wb = Workbook()
    overview = wb.active
    overview.title = 'Tổng quan'
    ws = wb.create_sheet('Lịch học')
    weekly = wb.create_sheet('Theo tuần')

    # ---------- Lịch học ----------
    cols = ['Ngày', 'Thứ', 'Tuần', 'Loại', 'Section', 'Chủ đề', 'Nội dung', 'Nhiệm vụ',
            'Phút KH', 'Số câu', 'Mục tiêu', 'Trạng thái', 'Phút thực tế', 'Mức hiểu (1–5)',
            'Điểm', 'Tình trạng', 'Ghi chú']
    header(ws, 1, cols, [11, 5, 6, 10, 7, 22, 30, 72, 8, 7, 9, 11, 9, 9, 8, 15, 32])
    ws.row_dimensions[1].height = 30

    first = 2
    last = first + len(plan) - 1
    full_count = 0
    for i, p in enumerate(plan):
        r = first + i
        if is_full(p['tasks']):
            full_count += 1
        log = logs.get(p['date'], {})
        score = score_for(p, full_count, scores)
        values = [
            to_date(p['date']), p['dow'], int(p['week']), TYPE_LABELS.get(p['type'], p['type']),
            p['section'], p['topic'], p['title'], p['tasks'],
            int(p['minutes']), int(p['questions']),
            int(p['target']) / 100 if p['target'] else None,
            STATUS_LABELS.get(log.get('status')), int(log['minutes']) if log.get('minutes') else None,
            int(log['confidence']) if log.get('confidence') else None,
            score,
            (f'=IF(OR($D{r}="THI",$D{r}="Nghỉ"),"",IF($L{r}="Hoàn thành",IF(AND($O{r}<>"",$K{r}<>""),'
             f'IF($O{r}>=$K{r},"Xong · đạt","Xong · chưa đạt"),"Xong"),'
             f'IF($L{r}="Một phần","Làm dở",IF($L{r}="Bỏ buổi","Bỏ buổi (nợ)",'
             f'IF($A{r}<TODAY(),"NỢ",IF($A{r}=TODAY(),"Hôm nay",""))))))'),
            log.get('notes') or None,
        ]
        is_rest = p['dow'] in ('T7', 'CN') or 'lễ' in p['title']
        fill = FILLS.get(p['type']) or (FILLS['weekend'] if is_rest else None)
        for col, v in enumerate(values, start=1):
            c = ws.cell(row=r, column=col, value=v)
            c.font = font(bold=p['type'] == 'exam', color='FFFFFF' if p['type'] == 'exam' else None)
            c.border = BORDER
            c.alignment = Alignment(vertical='top', wrap_text=col in (6, 7, 8, 17),
                                    horizontal='center' if col in (2, 3, 4, 5, 9, 10, 11, 12, 13, 14, 15) else None)
            if fill:
                c.fill = fill
        ws.cell(row=r, column=1).number_format = 'dd/mm/yyyy'
        ws.cell(row=r, column=11).number_format = '0%'
        ws.cell(row=r, column=15).number_format = '0%'
        lines = max(math.ceil(len(p['tasks']) / 70), math.ceil(len(p['title']) / 28),
                    math.ceil(len(log.get('notes') or '') / 30), 1)
        ws.row_dimensions[r].height = 13.5 * lines + 3

    data = f'$A${first}:$Q${last}'
    ws.conditional_formatting.add(data, FormulaRule(
        formula=[f'$A{first}=TODAY()'], stopIfTrue=True,
        fill=PatternFill('solid', fgColor='FFF2CC', bgColor='FFF2CC'), font=Font(bold=True)))
    ws.conditional_formatting.add(data, FormulaRule(
        formula=[f'OR($P{first}="NỢ",$P{first}="Bỏ buổi (nợ)")'], stopIfTrue=True,
        fill=PatternFill('solid', fgColor='FFC7CE', bgColor='FFC7CE'), font=Font(color='9C0006')))
    ws.conditional_formatting.add(f'$P${first}:$P${last}', FormulaRule(
        formula=[f'LEFT($P{first},4)="Xong"'],
        fill=PatternFill('solid', fgColor='C6EFCE', bgColor='C6EFCE'), font=Font(color='006100')))
    ws.freeze_panes = 'B2'
    ws.auto_filter.ref = f'A1:Q{last}'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = '1:1'

    def rng(col):
        return f"'Lịch học'!${col}${first}:${col}${last}"

    # ---------- Theo tuần ----------
    header(weekly, 1, ['Tuần', 'Từ', 'Đến', 'Chủ đề chính', 'Mốc cuối tuần', 'Số buổi',
                       'Đã xong', 'Phút KH', 'Phút thực tế', '% hoàn thành'],
           [7, 11, 11, 55, 34, 9, 9, 10, 11, 12])
    weekly.row_dimensions[1].height = 30
    weeks = sorted({int(p['week']) for p in plan})
    for i, w in enumerate(weeks):
        r = 2 + i
        rows = [p for p in plan if int(p['week']) == w]
        topics = []
        for p in rows:
            if p['topic'] != 'Tổng hợp' and p['topic'] not in topics:
                topics.append(p['topic'])
        marks = [f"{p['title']} ≥ {p['target']}%" if p['target'] else p['title']
                 for p in rows if p['type'] in ('mock', 'exam') or is_full(p['tasks'])]
        values = [
            w, to_date(rows[0]['date']), to_date(rows[-1]['date']),
            ', '.join(topics) or 'Ôn tổng hợp', '\n'.join(marks) or None,
            f'=COUNTIFS({rng("C")},A{r},{rng("D")},"<>THI")',
            f'=COUNTIFS({rng("C")},A{r},{rng("L")},"Hoàn thành")+0.5*COUNTIFS({rng("C")},A{r},{rng("L")},"Một phần")',
            f'=SUMIFS({rng("I")},{rng("C")},A{r})',
            f'=SUMIFS({rng("M")},{rng("C")},A{r})',
            f'=IF(F{r}=0,"",G{r}/F{r})',
        ]
        for col, v in enumerate(values, start=1):
            c = weekly.cell(row=r, column=col, value=v)
            c.font = font()
            c.border = BORDER
            c.alignment = Alignment(vertical='top', wrap_text=col in (4, 5),
                                    horizontal='center' if col not in (4, 5) else None)
        weekly.cell(row=r, column=2).number_format = 'dd/mm'
        weekly.cell(row=r, column=3).number_format = 'dd/mm'
        weekly.cell(row=r, column=10).number_format = '0%'
        weekly.row_dimensions[r].height = 13.5 * max(math.ceil(len(values[3]) / 52), len(marks), 1) + 3
    tr = 2 + len(weeks)
    weekly.cell(row=tr, column=1, value='Tổng')
    for col, letter in ((6, 'F'), (7, 'G'), (8, 'H'), (9, 'I')):
        weekly.cell(row=tr, column=col, value=f'=SUM({letter}2:{letter}{tr - 1})')
    weekly.cell(row=tr, column=10, value=f'=IF(F{tr}=0,"",G{tr}/F{tr})').number_format = '0%'
    for col in range(1, 11):
        c = weekly.cell(row=tr, column=col)
        c.font = font(bold=True)
        c.border = BORDER
        c.fill = PatternFill('solid', fgColor='F2F2F2')
        c.alignment = Alignment(horizontal='center')
    weekly.freeze_panes = 'A2'

    # ---------- Tổng quan ----------
    ov = overview
    for letter, w in zip('ABCDEF', (30, 34, 12, 10, 14, 4)):
        ov.column_dimensions[letter].width = w
    ov['A1'] = f"Lịch ôn thi {cfg['exam_name']}"
    ov['A1'].font = font(bold=True, size=14, color='1F4E78')
    ov['A2'] = f"Cập nhật lúc {datetime.now():%d/%m/%Y %H:%M} · tạo tự động từ plan/schedule.csv và progress/"
    ov['A2'].font = font(italic=True, color='808080')
    ov['A3'] = ('Chỉ để xem — đừng sửa trực tiếp. Ghi buổi học bằng /checkin trong Claude Code; '
                'file này được tạo lại (hoặc chạy: python scripts/export_schedule_xlsx.py).')
    ov['A3'].font = font(italic=True, color='C00000')

    metrics = [
        ('Ngày thi', to_date(cfg['exam_date']), 'dd/mm/yyyy (ddd)'),
        ('Hôm nay', '=TODAY()', 'dd/mm/yyyy (ddd)'),
        ('Còn lại', '=B5-B6', '0 "ngày"'),
        ('Hôm nay học gì', f'=IFERROR(INDEX({rng("G")},MATCH(B6,{rng("A")},0)),"Không có lịch")', None),
        ('Buổi đến hạn (trước hôm nay)', f'=COUNTIFS({rng("A")},"<"&B6,{rng("D")},"<>THI",{rng("D")},"<>Nghỉ")', '0'),
        ('Đã hoàn thành', f'=COUNTIFS({rng("A")},"<"&B6,{rng("L")},"Hoàn thành")'
                          f'+0.5*COUNTIFS({rng("A")},"<"&B6,{rng("L")},"Một phần")', '0.0'),
        ('Tỷ lệ bám kế hoạch', '=IF(B9=0,"—",B10/B9)', '0%'),
        ('Nợ bài (buổi)', f'=COUNTIFS({rng("A")},"<"&B6,{rng("D")},"<>THI",{rng("D")},"<>Nghỉ",{rng("L")},"")'
                          f'+COUNTIFS({rng("A")},"<"&B6,{rng("L")},"Bỏ buổi")', '0'),
        ('Phút học theo kế hoạch (đến hôm nay)', f'=SUMIFS({rng("I")},{rng("A")},"<="&B6)', '#,##0'),
        ('Phút học thực tế', f'=SUM({rng("M")})', '#,##0'),
    ]
    for i, (label, value, fmt) in enumerate(metrics):
        r = 5 + i
        ov.cell(row=r, column=1, value=label).font = font(bold=True)
        c = ov.cell(row=r, column=2, value=value)
        c.font = font(color='0000FF' if r == 5 else None)
        c.alignment = Alignment(horizontal='left', wrap_text=True)
        if fmt:
            c.number_format = fmt
        for col in (1, 2):
            ov.cell(row=r, column=col).border = BORDER
    ov['C5'] = '← từ course.json'
    ov['C5'].font = font(italic=True, color='808080', size=9)
    ov.conditional_formatting.add('B12', FormulaRule(
        formula=['B12>0'], fill=PatternFill('solid', fgColor='FFC7CE', bgColor='FFC7CE'), font=Font(color='9C0006', bold=True)))

    r0 = 16
    ov.cell(row=r0 - 1, column=1, value='Mốc thi thử').font = font(bold=True, size=12, color='1F4E78')
    for col, title in enumerate(['Đề', 'Ngày', 'Mục tiêu', 'Điểm', 'Kết quả'], start=1):
        c = ov.cell(row=r0, column=col, value=title)
        c.font = font(bold=True, color='FFFFFF')
        c.fill = HEADER_FILL
        c.border = BORDER
        c.alignment = Alignment(horizontal='center')
    mocks = [p for p in plan if p['type'] == 'mock' or is_full(p['tasks'])]
    for i, p in enumerate(mocks):
        r = r0 + 1 + i
        idx = f'MATCH(B{r},{rng("A")},0)'
        values = [p['title'], to_date(p['date']), int(p['target']) / 100 if p['target'] else None,
                  f'=IFERROR(IF(INDEX({rng("O")},{idx})="","",INDEX({rng("O")},{idx})),"")',
                  f'=IF(D{r}="","",IF(D{r}>=C{r},"Đạt","Chưa đạt"))']
        for col, v in enumerate(values, start=1):
            c = ov.cell(row=r, column=col, value=v)
            c.font = font()
            c.border = BORDER
            if col > 1:
                c.alignment = Alignment(horizontal='center')
        ov.cell(row=r, column=2).number_format = 'dd/mm (ddd)'
        ov.cell(row=r, column=3).number_format = '0%'
        ov.cell(row=r, column=4).number_format = '0%'
    mock_end = r0 + len(mocks)
    ov.conditional_formatting.add(f'E{r0 + 1}:E{mock_end}', FormulaRule(
        formula=[f'E{r0 + 1}="Đạt"'], fill=PatternFill('solid', fgColor='C6EFCE', bgColor='C6EFCE'), font=Font(color='006100')))
    ov.conditional_formatting.add(f'E{r0 + 1}:E{mock_end}', FormulaRule(
        formula=[f'E{r0 + 1}="Chưa đạt"'], fill=PatternFill('solid', fgColor='FFC7CE', bgColor='FFC7CE'), font=Font(color='9C0006')))

    s0 = mock_end + 3
    ov.cell(row=s0 - 1, column=1, value='Cấu trúc đề thi').font = font(bold=True, size=12, color='1F4E78')
    for col, title in enumerate(['Section', 'Tên', 'Trọng số', '~Số câu'], start=1):
        c = ov.cell(row=s0, column=col, value=title)
        c.font = font(bold=True, color='FFFFFF')
        c.fill = HEADER_FILL
        c.border = BORDER
        c.alignment = Alignment(horizontal='center')
    weights = cfg['section_weights']
    for i, key in enumerate(weights):
        r = s0 + 1 + i
        values = [key, cfg['sections'][key]['name'], weights[key] / 100, f'=ROUND(C{r}*{cfg["exam_format"]["scored_questions"]},0)']
        for col, v in enumerate(values, start=1):
            c = ov.cell(row=r, column=col, value=v)
            c.font = font(color='0000FF' if col == 3 else None)
            c.border = BORDER
        ov.cell(row=r, column=3).number_format = '0%'
    note_row = s0 + len(weights) + 2
    ef = cfg['exam_format']
    ov.cell(row=note_row, column=1, value=(
        f"Nguồn: Exam Guide chính thức bản {ef.get('release', '')} (file {cfg.get('exam_guide', '')}). "
        f"{ef['scored_questions']} câu tính điểm + {ef.get('unscored_questions', 0)} câu không tính điểm · "
        f"{ef['time_minutes']} phút · đậu scaled {ef.get('pass_scaled', '')} (≈ {ef['pass_score_pct']}%)")).font = font(italic=True, color='808080', size=9)

    lg = note_row + 2
    ov.cell(row=lg, column=1, value='Chú thích màu (sheet Lịch học)').font = font(bold=True, size=12, color='1F4E78')
    legend = [('FFF2CC', 'Hôm nay'), ('FFC7CE', 'Nợ bài (đã qua ngày mà chưa check-in, hoặc bỏ buổi)'),
              ('C6EFCE', 'Đã xong'), ('DDEBF7', 'Cuối tuần / ngày lễ (90 phút)'),
              ('FCE4D6', 'Mock 20 câu'), ('E4DFEC', 'Nước rút 7 ngày cuối'), ('C00000', 'Ngày thi')]
    for i, (color, text) in enumerate(legend):
        r = lg + 1 + i
        ov.cell(row=r, column=1).fill = PatternFill('solid', fgColor=color)
        ov.cell(row=r, column=1).border = BORDER
        ov.cell(row=r, column=2, value=text).font = font()

    wb.calculation.fullCalcOnLoad = True
    return wb


def main():
    global COURSE_DIR, COURSE_CFG
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Xuất lịch học ra Excel')
    add_course_arg(ap)
    failed = False
    for course in selected_courses(ap.parse_args()):
        COURSE_DIR, COURSE_CFG = course.dir, course.cfg
        out = course.dir / course.cfg.get('xlsx', f'Lich-hoc-{course.id}.xlsx')
        wb = build()
        try:
            wb.save(out)
        except PermissionError:
            print(f'Không ghi được {out.name}: file đang mở trong Excel. Đóng file rồi chạy lại.')
            failed = True
            continue
        print(f'[{course.short}] Đã tạo {out}')
    if failed:
        sys.exit(1)


if __name__ == '__main__':
    main()
