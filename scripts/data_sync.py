"""Sao lưu / đồng bộ DỮ LIỆU CÁ NHÂN sang một repo git private riêng của người học (repo khung public không chứa dữ liệu này).

    python scripts/data_sync.py init <url-repo-private>   # lần đầu trên máy đang có dữ liệu: tạo .data-git, commit, push
    python scripts/data_sync.py push [-m "ghi chú"]        # sao lưu thay đổi mới (sau check-in, làm đề, soạn bài...)
    python scripts/data_sync.py pull                       # lấy dữ liệu mới từ máy khác (chỉ fast-forward)
    python scripts/data_sync.py clone <url> [--force]      # máy mới / bản clone mới: tải dữ liệu về, ghi đè file trống
    python scripts/data_sync.py status                     # file cá nhân thay đổi chưa sao lưu
    python scripts/data_sync.py info                       # trạng thái dạng JSON (cổng web: khung ☁ Sao lưu dữ liệu)
    python scripts/data_sync.py reminder line|slack        # thêm workflow nhắc học buổi sáng vào repo dữ liệu (GitHub Actions)

Cách làm: repo dữ liệu là một git repo riêng nằm ở `.data-git/` (đã .gitignore), dùng chung thư mục làm việc với repo khung
(`git --git-dir=.data-git --work-tree=.`). Dữ liệu vẫn ở đúng chỗ cũ, không phải dời file. Repo dữ liệu chỉ theo dõi:
learner.json, learner.md, courses/<id>/{plan,progress,exams,reports,flashcards,notes (trừ html/),docs}/,
.github/workflows/data-*.yml. Không bao giờ đưa lên: .line-secret.json, .slack-secret.json, notes/html/, Excel, .cache/.

Repo dữ liệu phải là **private** (tạo trên GitHub: New repository → Private, không thêm README). Không bỏ qua git hook.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from courselib import ROOT, catalog

GIT_DIR = ROOT / '.data-git'
COURSE_PARTS = ('plan', 'progress', 'exams', 'reports', 'flashcards', 'notes', 'docs')
NEVER = ['.line-secret.json', '.slack-secret.json', 'courses/*/notes/html', '*.xlsx', '.cache', '__pycache__']
WORKFLOW_DIR = ROOT / 'templates' / 'data-repo' / 'workflows'


def git(*args, check=True, quiet=False):
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
    cmd = ['git', f'--git-dir={GIT_DIR}', f'--work-tree={ROOT}', *args]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env, timeout=300)
    if check and r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip() or f'git {" ".join(args)} lỗi {r.returncode}')
    if not quiet and r.stdout.strip() and args[0] in ('push', 'pull', 'merge'):
        print(r.stdout.strip())
    return r


def pathspecs():
    """Đường dẫn cá nhân hiện có trên máy (git add -f theo từng đường dẫn, vì .gitignore của repo khung loại chúng)."""
    out = [p for p in ('learner.json', 'learner.md') if (ROOT / p).exists()]
    for e in catalog().get('courses', []):
        for part in COURSE_PARTS:
            if (ROOT / e['dir'] / part).exists():
                out.append(f'{e["dir"]}/{part}')
    wf = ROOT / '.github' / 'workflows'
    out += [f'.github/workflows/{f.name}' for f in sorted(wf.glob('data-*.yml'))] if wf.exists() else []
    return out


def excludes():
    return [f':(exclude,glob){p}' if '*' in p or '/' in p else f':(exclude){p}' for p in NEVER] + \
           [':(exclude,glob)**/*.xlsx', ':(exclude,glob)courses/*/notes/html/**',
            # file của repo khung nằm trong thư mục cá nhân: để repo khung quản lý, không sao lưu trùng
            ':(exclude,glob)courses/*/notes/release-updates.md']


def require_repo():
    if not GIT_DIR.exists():
        raise RuntimeError('chưa bật sao lưu dữ liệu — chạy: python scripts/data_sync.py init <url-repo-private>')


def setup_local_config():
    git('config', 'core.bare', 'false')
    git('config', 'status.showUntrackedFiles', 'no')   # thư mục làm việc chứa cả repo khung: chỉ quan tâm file đã theo dõi
    git('config', 'core.quotepath', 'off')


def stage():
    specs = pathspecs()
    if not specs:
        return []
    git('add', '-f', '-A', '--', *specs, *excludes())
    staged = [p for p in git('diff', '--cached', '--name-only').stdout.splitlines() if p]
    leak = [p for p in staged if p.endswith(('.line-secret.json', '.slack-secret.json')) or '/notes/html/' in p]
    if leak:
        git('reset', '-q')
        raise RuntimeError('dừng: phát hiện file không được sao lưu: ' + ', '.join(leak[:5]))
    return staged


def remote_error(url, timeout=30):
    """None nếu repo dữ liệu truy cập được (git ls-remote), ngược lại là lý do. Không ghi gì."""
    if not url:
        return 'chưa có URL repo dữ liệu'
    try:
        r = subprocess.run(['git', 'ls-remote', '--heads', url], cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 'quá thời gian kết nối (mạng?)'
    if r.returncode == 0:
        return None
    err = (r.stderr or r.stdout).strip()
    if re.search(r'not found|does not exist|does not appear to be a git repository|correct access rights', err, re.I):
        return 'repo không tồn tại hoặc tài khoản này không có quyền (đã tạo repo private chưa? đúng URL chưa?)'
    if re.search(r'Authentication|could not read Username|terminal prompts disabled|403|Permission denied', err, re.I):
        return 'chưa đăng nhập GitHub trên máy (chạy: gh auth login, rồi gh auth setup-git)'
    return err.splitlines()[-1][:300] if err else f'git ls-remote lỗi {r.returncode}'


def require_remote(url):
    """Repo dữ liệu chưa có / không liên kết được → dừng, KHÔNG commit gì (dữ liệu vẫn nguyên trên máy)."""
    err = remote_error(url)
    if err:
        raise RuntimeError(f'không liên kết được repo dữ liệu {url or ""} — {err}. Chưa commit / sao lưu gì; '
                           'dữ liệu vẫn chỉ nằm trên máy này.')


def current_remote():
    return git('remote', 'get-url', 'origin', check=False).stdout.strip()


def commit_and_push(message):
    require_remote(current_remote())   # kiểm tra TRƯỚC khi commit
    staged = stage()
    if staged:
        r = git('commit', '-m', message, check=False)
        if r.returncode != 0:
            raise RuntimeError('commit lỗi: ' + (r.stderr or r.stdout).strip()[-600:])
    r = git('push', '-u', 'origin', 'HEAD:main', check=False)
    if r.returncode != 0:
        raise RuntimeError(('đã commit trên máy nhưng ' if staged else '') + 'push lỗi: ' + (r.stderr or r.stdout).strip()[-600:])
    return len(staged)


def cmd_init(a):
    if GIT_DIR.exists():
        raise RuntimeError('.data-git đã có — dùng push / pull')
    if not (ROOT / 'learner.json').exists():
        raise RuntimeError('chưa có learner.json — mở Claude Code một lần (hook tự tạo) hoặc chạy /hoso trước')
    require_remote(a.url)   # repo private phải tạo trước và truy cập được; không thì không tạo .data-git, không commit
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(GIT_DIR)], check=True)
    try:
        setup_local_config()
        git('remote', 'add', 'origin', a.url)
        n = commit_and_push('Sao lưu dữ liệu học lần đầu')
    except Exception:
        shutil.rmtree(GIT_DIR, ignore_errors=True)   # lần đầu thất bại: bỏ .data-git dở dang để thử lại sạch
        raise
    print(f'✓ Đã kết nối repo dữ liệu, sao lưu {n} file và push lên {a.url}')


def cmd_push(a):
    require_repo()
    n = commit_and_push(a.message or 'Sao lưu dữ liệu học')
    print(f'✓ {n} file thay đổi đã sao lưu · đã push')


def cmd_pull(a):
    require_repo()
    dirty = [p for p in git('status', '--porcelain').stdout.splitlines() if p.strip()]
    if dirty:
        raise RuntimeError(f'có {len(dirty)} file dữ liệu chưa sao lưu — chạy push trước (hoặc xem bằng status)')
    require_remote(current_remote())
    git('fetch', 'origin')
    r = git('merge', '--ff-only', 'origin/main', check=False)
    if r.returncode != 0:
        raise RuntimeError('dữ liệu trên máy và trên repo đã rẽ nhánh (học trên 2 máy cùng lúc?) — xử lý thủ công: '
                           'git --git-dir=.data-git --work-tree=. pull')
    print('✓ Đã cập nhật dữ liệu từ repo private')


def cmd_clone(a):
    if GIT_DIR.exists():
        raise RuntimeError('.data-git đã có trên máy này — dùng pull')
    if (ROOT / 'learner.md').exists() and not a.force:
        raise RuntimeError('máy này đã có learner.md (đã có dữ liệu) — thêm --force để ghi đè bằng dữ liệu từ repo')
    tmp = ROOT / '.data-git.tmp'
    if tmp.exists():
        shutil.rmtree(tmp)
    r = subprocess.run(['git', 'clone', '-q', '--bare', a.url, str(tmp)], capture_output=True, text=True,
                       env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
    if r.returncode != 0:
        raise RuntimeError('clone lỗi: ' + (r.stderr or r.stdout).strip()[-600:])
    tmp.rename(GIT_DIR)
    setup_local_config()
    git('config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*')
    git('fetch', '-q', 'origin')
    git('checkout', '-f', 'main')   # ghi đè các file trống do hook tạo bằng dữ liệu đã sao lưu
    print('✓ Đã tải dữ liệu học về. Chạy python scripts/learner.py show để kiểm tra, rồi mở lại Claude Code.')


def cmd_status(a):
    require_repo()
    stage()
    changed = git('diff', '--cached', '--name-status').stdout.strip()
    git('reset', '-q')
    remote = git('remote', 'get-url', 'origin', check=False).stdout.strip() or '(chưa có remote)'
    print(f'Repo dữ liệu: {remote}')
    print(changed or 'Không có thay đổi chưa sao lưu.')


REMOTE_RE = re.compile(r'(https://github\.com/|git@github\.com:)[\w.-]+/[\w.-]+?(\.git)?/?')


def valid_remote(url: str) -> bool:
    """URL repo dữ liệu nhận từ trang web: chỉ GitHub (https://github.com/<chủ>/<repo>[.git] hoặc git@github.com:<chủ>/<repo>)."""
    return bool(REMOTE_RE.fullmatch(url.strip()))


def info() -> dict:
    """Trạng thái cho trang web: đã kết nối chưa, URL repo, số file chưa sao lưu, lần sao lưu gần nhất."""
    if not GIT_DIR.exists():
        return {'connected': False, 'profile': (ROOT / 'learner.md').exists()}
    remote = current_remote()
    reach = remote_error(remote, timeout=15)
    stage()
    pending = [p for p in git('diff', '--cached', '--name-only').stdout.splitlines() if p]
    git('reset', '-q')
    last = git('log', '-1', '--format=%cI', check=False).stdout.strip()
    return {'connected': True, 'remote': remote, 'reachable': reach is None, 'reach_error': reach or '', 'pending': len(pending), 'pending_files': pending[:20], 'last': last,
            'profile': (ROOT / 'learner.md').exists()}


def cmd_info(a):
    print(json.dumps(info(), ensure_ascii=False))


def cmd_reminder(a):
    require_repo()
    src = WORKFLOW_DIR / f'data-{a.kind}-reminder.yml'
    if not src.exists():
        raise RuntimeError(f'không có mẫu {src.relative_to(ROOT)}')
    upstream = a.app_repo
    if not upstream:
        url = subprocess.run(['git', 'remote', 'get-url', 'origin'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        m = re.search(r'github\.com[:/](.+?)(?:\.git)?$', url)
        upstream = m.group(1) if m else ''
    if not upstream:
        raise RuntimeError('không xác định được repo khung trên GitHub — thêm --app-repo <owner>/<repo>')
    dst = ROOT / '.github' / 'workflows' / src.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(src.read_text(encoding='utf-8').replace('{{APP_REPO}}', upstream), encoding='utf-8')
    print(f'✓ Tạo {dst.relative_to(ROOT).as_posix()} (repo khung: {upstream}). Chạy push để đưa lên repo dữ liệu, rồi thêm '
          f'secret {"LINE_CHANNEL_ACCESS_TOKEN, LINE_USER_ID" if a.kind == "line" else "SLACK_WEBHOOK_URL"} trong Settings của repo dữ liệu.')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('init')
    p.add_argument('url', help='URL repo private đã tạo trên GitHub (phải truy cập được, không thì không commit gì)')
    p = sub.add_parser('push')
    p.add_argument('-m', '--message', default='')
    sub.add_parser('pull')
    p = sub.add_parser('clone')
    p.add_argument('url')
    p.add_argument('--force', action='store_true')
    sub.add_parser('status')
    sub.add_parser('info', help='trạng thái dạng JSON (trang web dùng)')
    p = sub.add_parser('reminder')
    p.add_argument('kind', choices=('line', 'slack'))
    p.add_argument('--app-repo', help='owner/repo của repo khung public (mặc định: lấy từ remote origin)')
    a = ap.parse_args()
    try:
        {'init': cmd_init, 'push': cmd_push, 'pull': cmd_pull, 'clone': cmd_clone, 'status': cmd_status,
         'info': cmd_info, 'reminder': cmd_reminder}[a.cmd](a)
    except RuntimeError as e:
        print('✗ ' + str(e))
        sys.exit(1)


if __name__ == '__main__':
    main()
