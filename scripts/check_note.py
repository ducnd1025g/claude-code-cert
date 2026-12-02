"""Kiểm tra nhanh một note tóm tắt Skilljar trước khi export.

    python scripts/check_note.py courses/ccdv-f/notes/skilljar-ccdvf-xxx.md [--screens 22]

Báo: số mục "## Màn", fence ``` có cân không, heading "## " lạc ngoài fence, đoạn tiếng Nhật dài
(dấu hiệu chép nguyên văn), có bảng "Bẫy đề thi" và "Thuật ngữ" không. Exit 1 nếu có lỗi chặn.
"""
import argparse
import re
import sys
from pathlib import Path


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('note')
    ap.add_argument('--screens', type=int, help='số màn kỳ vọng (không tính màn hoàn thành)')
    a = ap.parse_args()
    lines = Path(a.note).read_text(encoding='utf-8').splitlines()
    text = '\n'.join(lines)
    problems, warnings = [], []

    fence, stray = False, []
    for i, line in enumerate(lines, 1):
        if line.strip().startswith('```'):
            fence = not fence
            continue
        if not fence and line.startswith('## ') and not re.match(r'## (Màn|CERT|Vị trí|Bản đồ|🎯|Thuật ngữ|Tổng|Nguồn)', line):
            stray.append(f'{i}: {line[:60]}')
    if fence:
        problems.append('fence ``` không cân (thiếu dấu đóng)')
    if stray:
        warnings.append('heading "## " lạ ngoài fence:\n    ' + '\n    '.join(stray))

    screens = len(re.findall(r'^## Màn ', text, re.M))
    if a.screens and screens < a.screens:
        problems.append(f'chỉ có {screens} mục "## Màn", kỳ vọng ≥ {a.screens}')

    jp = re.findall(r'[぀-ヿ一-鿿][぀-ヿ一-鿿　-〿＀-￯、。・ー]{40,}', text)
    if jp:
        warnings.append(f'{len(jp)} đoạn tiếng Nhật > 40 ký tự (kiểm tra có chép nguyên văn không): ' + ' | '.join(x[:30] for x in jp[:3]))
    for need in ('Bẫy đề thi', 'Thuật ngữ'):
        if need not in text:
            problems.append(f'thiếu mục "{need}"')
    warn_mark = text.count('⚠️')

    print(f'{a.note}: {len(lines)} dòng · {screens} mục Màn · {warn_mark} dấu ⚠️')
    for w in warnings:
        print('  ⚠ ' + w)
    for p in problems:
        print('  ✗ ' + p)
    if not problems:
        print('  ✓ OK')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
