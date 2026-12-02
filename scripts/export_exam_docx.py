"""Xuất đề và kết quả quiz/mock ra Word (.docx), lưu cạnh file md trong courses/<khóa>/exams/<yyyymmdd>/.

    python scripts/export_exam_docx.py --course ccdv-p <id>   # courses/ccdv-p/exams/*/<id>.md và mọi <id>.result*.md
    python scripts/export_exam_docx.py <id>                   # tìm trong mọi khóa; trùng id ở nhiều khóa → báo lỗi, cần --course
    python scripts/export_exam_docx.py courses/<khóa>/exams/<yyyymmdd>/<file>.md ...  # chỉ định file

Không bao giờ xuất *.key.md (đáp án chỉ ccd-grader được đọc trước khi chấm).
Code trong khối ``` được tô màu cú pháp: python, typescript/javascript, json, bash, sql, java.
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from courselib import ROOT, all_courses, resolve

BODY_FONT, BODY_EAST = 'Calibri', 'Yu Gothic'   # Calibri có đủ dấu tiếng Việt; Yu Gothic cho tiếng Nhật
CODE_FONT, CODE_EAST = 'Consolas', 'MS Gothic'
CONTENT_WIDTH_CM = 17.0                         # A4 (21 cm) trừ lề 2 × 2 cm
INDENT_CM = 0.63

# Bảng màu giống VS Code Light
C_KEYWORD, C_TYPE, C_STRING = '0000FF', '267F99', 'A31515'
C_COMMENT, C_NUMBER, C_ANNOT = '008000', '098658', '795E26'

APEX_KEYWORDS = {
    'public', 'private', 'protected', 'global', 'static', 'final', 'transient', 'void', 'class',
    'interface', 'enum', 'implements', 'extends', 'virtual', 'abstract', 'override', 'with',
    'without', 'inherited', 'sharing', 'new', 'return', 'if', 'else', 'for', 'while', 'do',
    'break', 'continue', 'try', 'catch', 'finally', 'throw', 'trigger', 'on', 'before', 'after',
    'insert', 'update', 'delete', 'undelete', 'upsert', 'merge', 'true', 'false', 'null', 'this',
    'super', 'instanceof', 'testmethod', 'webservice',
    # SOQL nhúng trong Apex
    'select', 'from', 'where', 'and', 'or', 'not', 'in', 'like', 'limit', 'order', 'by', 'group',
    'having', 'asc', 'desc', 'nulls', 'first', 'last', 'offset', 'security_enforced', 'user_mode',
    'system_mode', 'all', 'rows', 'update', 'typeof', 'when', 'then', 'end',
}
APEX_TYPES = {
    'string', 'integer', 'decimal', 'double', 'long', 'boolean', 'id', 'date', 'datetime', 'time',
    'object', 'sobject', 'list', 'set', 'map', 'blob', 'database', 'system', 'test', 'schema',
    'exception', 'dmlexception', 'queryexception', 'limitexception', 'trigger', 'apexpages',
}
JS_KEYWORDS = {
    'import', 'from', 'export', 'default', 'class', 'extends', 'const', 'let', 'var', 'function',
    'async', 'await', 'return', 'if', 'else', 'for', 'of', 'in', 'while', 'new', 'this', 'true',
    'false', 'null', 'undefined', 'try', 'catch', 'finally', 'throw', 'get', 'set', 'static',
}
SQL_KEYWORDS = {
    'select', 'from', 'where', 'and', 'or', 'not', 'in', 'like', 'limit', 'offset', 'order', 'by',
    'group', 'having', 'asc', 'desc', 'nulls', 'first', 'last', 'with', 'security_enforced',
    'user_mode', 'system_mode', 'typeof', 'when', 'then', 'else', 'end', 'find', 'returning',
    'all', 'rows', 'for', 'update', 'view', 'reference', 'includes', 'excludes', 'true', 'false',
    'null', 'count', 'sum', 'avg', 'min', 'max', 'rollup', 'cube', 'fields',
}
PY_KEYWORDS = {
    'def', 'class', 'return', 'if', 'elif', 'else', 'for', 'while', 'in', 'not', 'and', 'or', 'is',
    'import', 'from', 'as', 'with', 'try', 'except', 'finally', 'raise', 'async', 'await', 'yield',
    'lambda', 'pass', 'break', 'continue', 'global', 'nonlocal', 'none', 'true', 'false', 'self',
}
SH_KEYWORDS = {
    'if', 'then', 'else', 'elif', 'fi', 'for', 'do', 'done', 'while', 'case', 'esac', 'export',
    'echo', 'function', 'return', 'in', 'local',
}
JS_KEYWORDS |= {'interface', 'type', 'enum', 'implements', 'readonly', 'as', 'typeof', 'keyof',
                'string', 'number', 'boolean', 'void', 'any', 'unknown', 'never'}
LANGS = {
    'apex': ('apex', False), 'java': ('apex', False), 'cls': ('apex', False),
    'javascript': ('js', True), 'js': ('js', True), 'typescript': ('js', True), 'ts': ('js', True),
    'json': ('js', True),
    'python': ('py', False), 'py': ('py', False),
    'bash': ('sh', True), 'sh': ('sh', True), 'shell': ('sh', True), 'yaml': ('sh', True), 'yml': ('sh', True),
    'sql': ('sql', False),
}
KEYWORDS_BY_KIND = {'apex': APEX_KEYWORDS, 'js': JS_KEYWORDS, 'sql': SQL_KEYWORDS, 'py': PY_KEYWORDS,
                    'sh': SH_KEYWORDS}
TOKEN = re.compile(
    r"(?P<comment>//.*$|/\*.*?\*/|--.*$|#.*$)"
    r"|(?P<string>'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")"
    r"|(?P<annot>@\w+)"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
    r"|(?P<word>\b[A-Za-z_]\w*\b)"
)
INLINE = re.compile(r'(`[^`]+`|\*\*(?:[^*]|\*(?!\*))+?\*\*)')
MARKS = re.compile(r'([✓✗])')


def set_fonts(element, latin, east):
    """Gán font Latin + Đông Á cho style hoặc run (bỏ font theme mặc định)."""
    rpr = element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.insert(0, rfonts)
    for attr in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        rfonts.attrib.pop(qn(attr), None)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs'):
        rfonts.set(qn(attr), latin)
    rfonts.set(qn('w:eastAsia'), east)


def shade(element, fill):
    """Tô nền cho paragraph (pPr), cell (tcPr) hoặc run (rPr)."""
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    element.append(shd)


def box_border(paragraph, color='D0D7DE'):
    pbdr = OxmlElement('w:pBdr')
    for side in ('top', 'left', 'bottom', 'right'):
        b = OxmlElement(f'w:{side}')
        b.set(qn('w:val'), 'single')
        b.set(qn('w:sz'), '4')
        b.set(qn('w:space'), '4')
        b.set(qn('w:color'), color)
        pbdr.append(b)
    paragraph._p.get_or_add_pPr().append(pbdr)


def new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2)
    normal = doc.styles['Normal']
    normal.font.size = Pt(10.5)
    set_fonts(normal.element, BODY_FONT, BODY_EAST)
    normal.paragraph_format.space_after = Pt(4)
    for name, size in (('Heading 1', 16), ('Heading 2', 13), ('Heading 3', 11.5)):
        st = doc.styles[name]
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        set_fonts(st.element, BODY_FONT, BODY_EAST)
        st.paragraph_format.space_before = Pt(14 if name != 'Heading 3' else 10)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.keep_with_next = True
    for name in ('List Bullet', 'List Bullet 2', 'List Bullet 3'):
        set_fonts(doc.styles[name].element, BODY_FONT, BODY_EAST)
    return doc


def code_run(paragraph, text, color=None, bold=False, size=None):
    run = paragraph.add_run(text)
    set_fonts(run._element, CODE_FONT, CODE_EAST)
    if size:
        run.font.size = size
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    run.bold = bold
    return run


def text_runs(paragraph, text, bold=False, italic=False):
    text = re.sub(r'\\([*_|`#\\])', r'\1', text)
    for part in MARKS.split(text):
        if not part:
            continue
        run = paragraph.add_run(part)
        run.bold, run.italic = bold, italic
        if part == '✓':
            run.font.color.rgb = RGBColor(0x2E, 0x7D, 0x32)
        elif part == '✗':
            run.font.color.rgb = RGBColor(0xC6, 0x28, 0x28)


def add_inline(paragraph, text, bold=False, italic=False):
    """Markdown inline: **đậm**, `code`, ✓/✗ có màu."""
    for part in INLINE.split(text):
        if not part:
            continue
        if len(part) >= 2 and part[0] == '`' and part[-1] == '`':
            run = code_run(paragraph, part[1:-1], bold=bold)
            shade(run._element.get_or_add_rPr(), 'EFF1F3')
        elif len(part) >= 4 and part.startswith('**') and part.endswith('**'):
            add_inline(paragraph, part[2:-2], bold=True, italic=italic)
        else:
            text_runs(paragraph, part, bold, italic)


def highlight_line(paragraph, line, lang):
    kind, case_sensitive = LANGS.get(lang, (None, False))
    size = Pt(9)
    if kind is None:
        code_run(paragraph, line, size=size)
        return
    keywords = KEYWORDS_BY_KIND[kind]
    types = APEX_TYPES if kind == 'apex' else set()
    pos = 0
    for m in TOKEN.finditer(line):
        if m.lastgroup == 'comment' and ((m.group().startswith('--') and kind != 'sql') or
                                                (m.group().startswith('#') and kind not in ('py', 'sh'))):
            continue
        if m.start() > pos:
            code_run(paragraph, line[pos:m.start()], size=size)
        tok, group = m.group(), m.lastgroup
        if group == 'word':
            key = tok if case_sensitive else tok.lower()
            if key in keywords:
                code_run(paragraph, tok, C_KEYWORD, size=size)
            elif key in types:
                code_run(paragraph, tok, C_TYPE, size=size)
            else:
                code_run(paragraph, tok, size=size)
        else:
            color = {'comment': C_COMMENT, 'string': C_STRING, 'annot': C_ANNOT, 'number': C_NUMBER}[group]
            code_run(paragraph, tok, color, size=size)
        pos = m.end()
    if pos < len(line):
        code_run(paragraph, line[pos:], size=size)


def add_code_block(doc, lines, lang, level):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(INDENT_CM * level + 0.2)
    pf.right_indent = Cm(0.2)
    pf.space_before, pf.space_after = Pt(4), Pt(8)
    pf.line_spacing = 1.0
    shade(p._p.get_or_add_pPr(), 'F6F8FA')
    box_border(p)
    for i, line in enumerate(lines):
        if i:
            p.add_run().add_break()
        highlight_line(p, line.replace('\t', '    ') or ' ', lang)


def split_row(row):
    return [c.strip() for c in re.split(r'(?<!\\)\|', row.strip()[1:-1])]


def add_table(doc, rows):
    rows = [split_row(r) for r in rows]
    rows = [r for r in rows if not all(re.fullmatch(r':?-{3,}:?', c) for c in r if c)]
    ncols = max(len(r) for r in rows)
    rows = [r + [''] * (ncols - len(r)) for r in rows]
    lengths = [max(min(len(r[c]), 60) for r in rows) + 4 for c in range(ncols)]
    widths = [CONTENT_WIDTH_CM * n / sum(lengths) for n in lengths]
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.width = Cm(widths[c])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            add_inline(p, value, bold=(r == 0))
            for run in p.runs:
                run.font.size = Pt(9.5)
            if r == 0:
                shade(cell._tc.get_or_add_tcPr(), 'DCE6F2')
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def convert(md_path, out_path):
    lines = md_path.read_text(encoding='utf-8-sig').splitlines()
    doc = new_document()
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        indent = len(line) - len(line.lstrip(' '))
        level = indent // 2
        if s.startswith('```'):
            lang = s[3:].strip().lower()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                raw = lines[i]
                code.append(raw[indent:] if raw[:indent].strip() == '' else raw)
                i += 1
            i += 1
            add_code_block(doc, code, lang, level)
            continue
        if not s:
            i += 1
            continue
        if s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows)
            continue
        i += 1
        m = re.match(r'(#{1,6})\s+(.*)', line)
        if m:
            add_inline(doc.add_heading(level=min(len(m.group(1)), 3)), m.group(2))
            continue
        m = re.match(r'\s*[-*]\s+(.*)', line)
        if m:
            p = doc.add_paragraph(style=('List Bullet', 'List Bullet 2', 'List Bullet 3')[min(level, 2)])
            add_inline(p, m.group(1))
            continue
        m = re.match(r'\s*(\d+)\.\s+(.*)', line)
        if m:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(INDENT_CM * (level + 1))
            p.paragraph_format.first_line_indent = Cm(-INDENT_CM)
            p.add_run(f'{m.group(1)}.\t')
            add_inline(p, m.group(2))
            continue
        m = re.match(r'([A-F])\.\s+(.*)', s)
        if m and indent == 0:                      # lựa chọn A–F của câu hỏi
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(INDENT_CM)
            p.paragraph_format.first_line_indent = Cm(-0.5)
            p.paragraph_format.space_after = Pt(3)
            p.add_run(f'{m.group(1)}.  ').bold = True
            add_inline(p, m.group(2))
            continue
        if s.startswith('>'):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(INDENT_CM)
            shade(p._p.get_or_add_pPr(), 'F3F6FA')
            add_inline(p, s.lstrip('>').strip(), italic=True)
            continue
        p = doc.add_paragraph()
        if level:
            p.paragraph_format.left_indent = Cm(INDENT_CM * level)
        add_inline(p, s)
    doc.save(out_path)


def targets(args, courses):
    for arg in args:
        path = Path(arg)
        if path.suffix == '.md':
            yield path if path.is_absolute() else (Path.cwd() / path)
            continue
        hits = {}
        for c in courses:
            exams = c.dir / 'exams'
            found = sorted(exams.glob(f'*/{arg}.md')) + sorted(exams.glob(f'*/{arg}.result*.md'))
            if found:
                hits[c.id] = found
        if not hits:
            print(f'Không tìm thấy đề hoặc kết quả cho "{arg}" trong courses/*/exams/<yyyymmdd>/', file=sys.stderr)
        elif len(hits) > 1:
            print(f'Id "{arg}" có ở nhiều khóa ({", ".join(hits)}): chạy lại với --course <khóa>', file=sys.stderr)
        else:
            yield from next(iter(hits.values()))


def main(args):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    courses = all_courses()
    if args[:1] in (['--course'], ['-c']) and len(args) >= 2:
        courses, args = [resolve(args[1])], args[2:]
    if not args:
        print(__doc__)
        return 1
    exported = 0
    for md in targets(args, courses):
        if md.name.endswith('.key.md'):
            print(f'Bỏ qua {md.name}: không xuất file đáp án.', file=sys.stderr)
            continue
        out = md.with_suffix('.docx')
        convert(md, out)
        exported += 1
        print(f'Đã xuất {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}')
    return 0 if exported else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
