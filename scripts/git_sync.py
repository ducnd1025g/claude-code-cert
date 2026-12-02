"""Commit (và push nếu muốn) phần DÙNG CHUNG của repo — gọi từ trang cổng courses/index.html qua notes_server.py, hoặc dòng lệnh.

    python scripts/git_sync.py status [--json]                 # nhánh, remote, file sẽ được commit, file bị chặn
    python scripts/git_sync.py commit [-m "nội dung"] [--push] # git add -A (theo .gitignore) → commit → push (tùy chọn)
    python scripts/git_sync.py check                           # CI (.github/workflows/guard.yml): exit 1 nếu repo chứa file cá nhân

Chỉ những file không bị .gitignore mới được commit: script, agent / skill, CLAUDE.md, README, danh mục khóa, course.json,
COURSE.md, Exam Guide, note Skilljar, release-updates.md. Dữ liệu cá nhân (learner.*, plan/, progress/, exams/, flashcards/,
các note khác, log) bị .gitignore loại ra. Script từ chối commit nếu:
- có file cá nhân / bí mật đang bị git theo dõi hoặc lọt vào danh sách stage (learner.json, learner.md, *.key.md trong exams/,
  .line-secret.json, .slack-secret.json, .env...);
- đang ở giữa merge / rebase, hoặc không có gì để commit.
Chỉ chạy trên máy maintainer (learner.json → learner.maintainer = true, bật bằng `python scripts/learner.py maintainer --on`);
máy người dùng khác bị từ chối, và trang cổng không hiện khung 🔁.
Không bỏ qua git hook (không dùng --no-verify). Push lên upstream của nhánh hiện tại; nhánh chưa có upstream thì báo lỗi.
"""
import argparse
import fnmatch
import json
import os
import subprocess
import sys
from collections import Counter

from courselib import ROOT, is_maintainer

NOT_MAINTAINER = ('chỉ người duy trì repo mới commit / push từ đây. Người dùng: lấy bản mới bằng git pull; báo lỗi / đề xuất '
                  'qua Issues trên GitHub. (Maintainer bật bằng: python scripts/learner.py maintainer --on)')

BLOCK_PATTERNS = ['learner.json', 'learner.md', '.line-secret.json', '.slack-secret.json', '.env', '*.env', '*.pem', '*.key',
                  'courses/*/exams/*', 'courses/*/plan/*', 'courses/*/progress/*', 'courses/*/flashcards/*',
                  'courses/*/reports/*', '.vscode/*', '.cache/*', '.data-git/*', '.github/workflows/data-*.yml',
                  '*.pdf', '*.xlsx', 'courses/index.html']
# Trong notes/ chỉ release-updates.md là tài liệu chung. Note Skilljar (nội dung khóa học partner) và bài học là dữ liệu cá nhân.
ALLOW_IN_NOTES = ['courses/*/notes/release-updates.md']


def git(*args, check=True):
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}   # chạy từ web: không treo chờ nhập mật khẩu trong terminal
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace',
                       env=env, timeout=120)
    if check and r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip() or f'git {" ".join(args)} lỗi {r.returncode}')
    return r


def blocked(path):
    if any(fnmatch.fnmatch(path, p) for p in BLOCK_PATTERNS):
        return True
    if fnmatch.fnmatch(path, 'courses/*/notes/*') and not any(fnmatch.fnmatch(path, p) for p in ALLOW_IN_NOTES):
        return True
    return False


def changes():
    """[(mã trạng thái, đường dẫn)] của thay đổi chưa commit, đã lọc theo .gitignore (git status không liệt kê file ignore)."""
    out = git('-c', 'core.quotepath=off', 'status', '--porcelain=v1', '-z', '--untracked-files=all').stdout
    items, parts, i = [], out.split('\0'), 0
    while i < len(parts):
        e = parts[i]
        if not e:
            i += 1
            continue
        code, path = e[:2], e[3:]
        if code[0] in 'RC':  # rename/copy: mục kế tiếp là đường dẫn cũ
            i += 1
        items.append((code, path))
        i += 1
    return items


def state():
    branch = git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    upstream = git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}', check=False)
    upstream = upstream.stdout.strip() if upstream.returncode == 0 else ''
    ahead = behind = 0
    if upstream:
        lr = git('rev-list', '--left-right', '--count', f'{upstream}...HEAD', check=False).stdout.split()
        if len(lr) == 2:
            behind, ahead = int(lr[0]), int(lr[1])
    gitdir = ROOT / '.git'
    busy = any((gitdir / n).exists() for n in ('MERGE_HEAD', 'rebase-merge', 'rebase-apply', 'CHERRY_PICK_HEAD'))
    items = changes()
    tracked_personal = [p for p in git('-c', 'core.quotepath=off', 'ls-files', '-ci', '--exclude-standard').stdout.splitlines() if p]
    bad = sorted({p for _, p in items if blocked(p)} | set(tracked_personal))
    return {'branch': branch, 'upstream': upstream, 'ahead': ahead, 'behind': behind, 'busy': busy,
            'changes': [{'code': c.strip() or c, 'path': p} for c, p in items], 'blocked': bad,
            'remote': bool(git('remote', check=False).stdout.strip())}


def auto_message(items):
    groups = Counter()
    for _, p in items:
        top = p.split('/')
        if top[0] == 'courses' and len(top) > 2:
            groups[f'{top[1]}/{top[2]}'] += 1
        elif top[0] in ('.claude', 'scripts', '.github'):
            groups[top[0] + ('/' + top[1] if len(top) > 2 else '')] += 1
        else:
            groups[top[0]] += 1
    head = ', '.join(f'{k} ({n})' for k, n in groups.most_common(4))
    more = f' và {len(groups) - 4} nhóm khác' if len(groups) > 4 else ''
    return f'Cập nhật {len(items)} file: {head}{more}'


def commit(message='', push=False):
    if not is_maintainer():
        raise RuntimeError(NOT_MAINTAINER)
    st = state()
    if st['busy']:
        raise RuntimeError('repo đang ở giữa merge / rebase / cherry-pick — xử lý trong terminal trước')
    if st['blocked']:
        raise RuntimeError('có file cá nhân / bí mật sẽ bị đưa lên: ' + ', '.join(st['blocked'][:8])
                           + ' — thêm vào .gitignore hoặc gỡ bằng git rm --cached rồi thử lại')
    if not st['changes'] and not (push and st['ahead']):
        raise RuntimeError('không có thay đổi nào để commit')
    out = {'committed': False, 'pushed': False}
    if st['changes']:
        git('add', '-A')
        staged = [p for p in git('-c', 'core.quotepath=off', 'diff', '--cached', '--name-only').stdout.splitlines() if p]
        leak = [p for p in staged if blocked(p)]
        if leak:
            git('reset', '-q')
            raise RuntimeError('dừng: phát hiện file cá nhân trong danh sách stage: ' + ', '.join(leak[:8]))
        msg = message.strip() or auto_message(st['changes'])
        r = git('commit', '-m', msg, check=False)
        if r.returncode != 0:
            raise RuntimeError('commit lỗi (git hook?): ' + (r.stderr or r.stdout).strip()[-800:])
        out.update(committed=True, files=len(staged), message=msg,
                   sha=git('rev-parse', '--short', 'HEAD').stdout.strip())
    if push:
        if not st['remote']:
            raise RuntimeError('repo chưa có remote — đã commit nhưng không push được')
        args = ['push'] if st['upstream'] else ['push', '-u', 'origin', st['branch']]
        r = git(*args, check=False)
        if r.returncode != 0:
            raise RuntimeError(('đã commit ' + out.get('sha', '') + ' nhưng ' if out['committed'] else '')
                               + 'push lỗi: ' + (r.stderr or r.stdout).strip()[-800:])
        out['pushed'] = True
    out['state'] = state()
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('status')
    p.add_argument('--json', action='store_true')
    sub.add_parser('check')
    p = sub.add_parser('commit')
    p.add_argument('-m', '--message', default='')
    p.add_argument('--push', action='store_true')
    a = ap.parse_args()
    try:
        if a.cmd == 'check':   # không cần maintainer: CI và người đóng góp đều chạy được
            files = [f for f in git('-c', 'core.quotepath=off', 'ls-files').stdout.splitlines() if f]
            bad = [f for f in files if blocked(f)]
            if bad:
                print('✗ Repo chứa file cá nhân / bản quyền / bí mật — gỡ ra trước khi merge:')
                for f in bad:
                    print('   ' + f)
                sys.exit(1)
            print(f'✓ {len(files)} file, không có dữ liệu cá nhân.')
            return
        if a.cmd == 'status':
            if not is_maintainer():
                raise RuntimeError(NOT_MAINTAINER)
            st = state()
            if a.json:
                print(json.dumps(st, ensure_ascii=False, indent=2))
                return
            print(f'Nhánh {st["branch"]}' + (f' → {st["upstream"]} (trước {st["ahead"]}, sau {st["behind"]})' if st['upstream'] else ' (chưa có upstream)'))
            for c in st['changes']:
                print(f'  {c["code"]:>2} {c["path"]}' + ('   ⛔ cá nhân' if c['path'] in st['blocked'] else ''))
            if st['blocked']:
                print('⛔ Bị chặn: ' + ', '.join(st['blocked']))
            if not st['changes']:
                print('Không có thay đổi.')
        else:
            r = commit(a.message, a.push)
            print(('✓ commit ' + r['sha'] + ' · ' + r['message'] if r['committed'] else '(không có commit mới)')
                  + (' · đã push' if r['pushed'] else ''))
    except RuntimeError as e:
        print('✗ ' + str(e))
        sys.exit(1)


if __name__ == '__main__':
    main()
