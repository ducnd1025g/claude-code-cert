"""Sao lưu / đồng bộ DỮ LIỆU CÁ NHÂN sang một repo git private riêng của người học (repo khung public không chứa dữ liệu này).

    python scripts/data_sync.py check <url>               # repo có phù hợp không (rỗng / dữ liệu học hợp lệ) — không đổi gì
    python scripts/data_sync.py init <url-repo-private>   # kết nối lần đầu (clone <url> là tên khác của cùng lệnh):
                                                          #   repo rỗng → sao lưu dữ liệu trên máy lên
                                                          #   repo có dữ liệu hợp lệ → kéo về; file khác nhau GIỮ BẢN TRÊN MÁY
                                                          #     (file mẫu trống do hook tạo thì lấy bản trên repo)
                                                          #   repo không phù hợp (file lạ, learner.json hỏng, không có main) → dừng
    python scripts/data_sync.py push [-m "ghi chú"]        # sao lưu; repo có commit từ máy khác → merge, xung đột giữ bản máy
    python scripts/data_sync.py pull                       # đồng bộ hai chiều (như push): kéo về + đẩy lên, xung đột giữ bản máy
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
import stat
import sys
import tempfile
from pathlib import Path

from courselib import ROOT, blank_templates, catalog

GIT_DIR = ROOT / '.data-git'
COURSE_PARTS = ('plan', 'progress', 'exams', 'reports', 'flashcards', 'notes', 'docs')
NEVER = ['.line-secret.json', '.slack-secret.json', 'courses/*/notes/html', '*.xlsx', '.cache', '__pycache__']
WORKFLOW_DIR = ROOT / 'templates' / 'data-repo' / 'workflows'


# Đường dẫn được phép có trong repo dữ liệu (đúng những gì stage() đưa lên). File khác → repo "không phù hợp".
PERSONAL_RE = re.compile(r'learner\.json|learner\.md|courses/[\w.-]+/(plan|progress|exams|reports|flashcards|notes|docs)/.+'
                         r'|\.github/workflows/data-[\w.-]+\.ya?ml')
NOT_PERSONAL_RE = re.compile(r'courses/[^/]+/notes/(html/.*|release-updates\.md)|.*\.xlsx|.*-secret\.json')
GITHUB_INIT_RE = re.compile(r'(README|LICENSE)(\.\w+)?|\.gitignore|\.gitattributes')   # GitHub tạo khi tick "Add README"...


def git(*args, check=True, quiet=False, git_dir=None, input=None, binary=False):
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
    cmd = ['git', f'--git-dir={git_dir or GIT_DIR}', f'--work-tree={ROOT}', *args]
    enc = {} if binary else dict(text=True, encoding='utf-8', errors='replace')
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, env=env, timeout=300, input=input, **enc)
    if binary:
        if check and r.returncode != 0:
            raise RuntimeError(r.stderr.decode('utf-8', 'replace').strip() or f'git {" ".join(args)} lỗi {r.returncode}')
        return r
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


def rmtree(path: Path):
    """Xóa thư mục git (Windows: object của git là file chỉ đọc → bỏ thuộc tính rồi xóa)."""
    def force(func, p, *_):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if path.exists():
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=force)
        else:
            shutil.rmtree(path, onerror=force)


def is_personal(path: str) -> bool:
    return bool(PERSONAL_RE.fullmatch(path)) and not NOT_PERSONAL_RE.fullmatch(path)


def inspect(git_dir: Path, ref: str) -> dict:
    """Phân loại nội dung repo dữ liệu (không ghi gì vào thư mục làm việc):
    empty = chưa có commit · github-init = chỉ có README/LICENSE/.gitignore do GitHub tạo · data = dữ liệu học hợp lệ ·
    invalid = không phù hợp (problems: lý do)."""
    heads = [h for h in git('for-each-ref', '--format=%(refname)', 'refs/heads', 'refs/remotes/origin',
                            git_dir=git_dir).stdout.split() if not h.endswith('/HEAD')]
    if not heads:
        return {'kind': 'empty'}
    if git('rev-parse', '--verify', '-q', ref, git_dir=git_dir, check=False).returncode != 0:
        names = ', '.join(sorted({h.rsplit('/', 1)[-1] for h in heads}))
        return {'kind': 'invalid', 'problems': [f'không có nhánh main (repo có: {names})']}
    files = [f for f in git('-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', ref,
                            git_dir=git_dir).stdout.splitlines() if f]
    personal = [f for f in files if is_personal(f)]
    extras = [f for f in files if not is_personal(f)]
    bad = [f for f in extras if not GITHUB_INIT_RE.fullmatch(f)]
    problems = []
    if bad:
        problems.append(f'có {len(bad)} file không phải dữ liệu học: ' + ', '.join(bad[:5]) + (' …' if len(bad) > 5 else ''))
    if personal and 'learner.json' not in personal:
        problems.append('thiếu learner.json')
    elif personal:
        try:
            st = json.loads(git('show', f'{ref}:learner.json', git_dir=git_dir).stdout)
            if not isinstance(st, dict) or not ({'learner', 'courses'} & set(st)):
                problems.append('learner.json không đúng định dạng (thiếu learner / courses)')
        except (ValueError, RuntimeError):
            problems.append('learner.json không đọc được (JSON lỗi)')
    if problems:
        return {'kind': 'invalid', 'problems': problems}
    last = git('log', '-1', '--format=%cI %s', ref, git_dir=git_dir, check=False).stdout.strip()
    courses = sorted({f.split('/')[1] for f in personal if f.startswith('courses/')})
    return {'kind': 'data' if personal else 'github-init', 'personal': personal, 'extras': extras, 'last': last,
            'courses': courses}


def describe(rep: dict) -> str:
    if rep['kind'] == 'empty':
        return 'repo rỗng'
    if rep['kind'] == 'github-init':
        return 'repo chỉ có ' + ', '.join(rep['extras']) + ' do GitHub tạo (coi như rỗng)'
    if rep['kind'] == 'invalid':
        return 'không phù hợp — ' + '; '.join(rep['problems'])
    return (f'dữ liệu học: {len(rep["personal"])} file, khóa {", ".join(rep["courses"]) or "—"}, '
            f'lần sao lưu cuối {rep["last"][:10]}')


def same(a: bytes, b: bytes) -> bool:
    return a.replace(b'\r\n', b'\n') == b.replace(b'\r\n', b'\n')


def commit_and_push(message):
    """Commit thay đổi trên máy rồi push. Repo có commit mới từ máy khác → merge trước; xung đột → GIỮ BẢN TRÊN MÁY.
    → (số file máy này đẩy lên, số file kéo về, [file xung đột đã giữ bản máy])."""
    require_remote(current_remote())   # kiểm tra TRƯỚC khi commit
    staged = stage()
    if staged:
        r = git('commit', '-m', message, check=False)
        if r.returncode != 0:
            raise RuntimeError('commit lỗi: ' + (r.stderr or r.stdout).strip()[-600:])
    pulled, kept = merge_remote()
    r = git('push', '-u', 'origin', 'HEAD:main', check=False)
    if r.returncode != 0:
        raise RuntimeError(('đã commit trên máy nhưng ' if staged else '') + 'push lỗi: ' + (r.stderr or r.stdout).strip()[-600:])
    return len(staged), pulled, kept


def merge_remote():
    """fetch + merge origin/main vào dữ liệu trên máy; xung đột → giữ bản trên máy. → (số file kéo về, [file giữ bản máy])."""
    git('fetch', '-q', 'origin')
    if git('rev-parse', '--verify', '-q', 'refs/remotes/origin/main', check=False).returncode != 0:
        return 0, []                       # repo còn rỗng
    rep = inspect(GIT_DIR, 'refs/remotes/origin/main')
    if rep['kind'] == 'invalid':
        raise RuntimeError('repo dữ liệu trên GitHub ' + describe(rep) + '. Chưa đồng bộ gì (đã commit trên máy).')
    before = git('rev-parse', '-q', '--verify', 'HEAD', check=False).stdout.strip()
    if not before:
        return 0, []
    if git('merge-base', '--is-ancestor', 'refs/remotes/origin/main', 'HEAD', check=False).returncode == 0:
        return 0, []                       # máy đã chứa mọi thứ của repo
    kept = []
    r = git('merge', '--no-edit', '-X', 'ours', '-m', 'Đồng bộ dữ liệu học (xung đột: giữ bản trên máy)',
            'refs/remotes/origin/main', check=False)
    if r.returncode != 0:
        kept = [p for p in git('-c', 'core.quotepath=off', 'diff', '--name-only', '--diff-filter=U').stdout.splitlines() if p]
        if not kept:
            git('merge', '--abort', check=False)
            raise RuntimeError('merge dữ liệu lỗi: ' + (r.stderr or r.stdout).strip()[-400:])
        for p in kept:                     # xung đột sửa / xóa: giữ đúng trạng thái trên máy
            if git('cat-file', '-e', f':2:{p}', check=False).returncode == 0:
                git('checkout', '--ours', '--', p)
                git('add', '-f', '--', p)
            else:
                git('rm', '-q', '--', p, check=False)
        git('commit', '--no-edit')
    pulled = [p for p in git('diff', '--name-only', before, 'HEAD').stdout.splitlines() if p]
    return len(pulled), kept


def connect(url):
    """Kết nối repo dữ liệu (init — máy đã có dữ liệu — và clone — máy mới — là cùng một việc):
    repo rỗng → sao lưu dữ liệu trên máy lên · repo có dữ liệu hợp lệ → kéo về, file khác nhau GIỮ BẢN TRÊN MÁY (trừ file
    mẫu trống do hook tạo) rồi đẩy phần của máy lên · repo không phù hợp → dừng, không thay đổi gì trên máy."""
    if GIT_DIR.exists():
        raise RuntimeError('.data-git đã có — máy này đã kết nối repo dữ liệu; dùng push / pull')
    require_remote(url)
    tmp = ROOT / '.data-git.tmp'
    rmtree(tmp)
    r = subprocess.run(['git', 'clone', '-q', '--bare', url, str(tmp)], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
    if r.returncode != 0:
        rmtree(tmp)
        raise RuntimeError('tải repo dữ liệu lỗi: ' + (r.stderr or r.stdout).strip()[-600:])
    try:
        rep = inspect(tmp, 'main')
        if rep['kind'] == 'invalid':
            raise RuntimeError(f'repo {url} {describe(rep)}. Chưa thay đổi gì trên máy — dùng một repo private rỗng mới, '
                               'hoặc repo đã sao lưu bằng data_sync.py.')
        if rep['kind'] != 'data' and not (ROOT / 'learner.json').exists():
            raise RuntimeError('repo chưa có dữ liệu và máy này cũng chưa có learner.json — mở Claude Code một lần '
                               '(hook tự tạo) hoặc khởi tạo hồ sơ trước')
    except Exception:
        rmtree(tmp)
        raise
    tmp.rename(GIT_DIR)
    restored, kept = [], []
    try:
        setup_local_config()
        git('config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*')
        git('fetch', '-q', 'origin')
        if rep['kind'] != 'empty':
            git('read-tree', 'main')       # index = nội dung repo; thư mục làm việc chưa bị đụng
            blanks = {k: v.encode('utf-8') for k, v in blank_templates().items()}
            for p in rep.get('personal', []):
                local = ROOT / p
                if not local.exists():
                    restored.append(p)
                    continue
                mine = local.read_bytes()
                if same(mine, git('show', f'main:{p}', binary=True).stdout):
                    continue
                if p in blanks and same(mine, blanks[p]):
                    restored.append(p)     # file mẫu trống trên máy → lấy dữ liệu thật từ repo
                else:
                    kept.append(p)         # khác nhau → giữ bản trên máy
            if restored:
                git('checkout-index', '-f', '-z', '--stdin', input='\0'.join(restored) + '\0')   # \0: Windows đổi \n → \r\n
            if rep.get('extras'):          # README / LICENSE do GitHub tạo: bỏ khỏi repo dữ liệu, không đụng file trên máy
                git('rm', '-q', '--cached', '--', *rep['extras'])
        n, _, _ = commit_and_push('Kết nối máy: đồng bộ dữ liệu học (khác nhau → giữ bản trên máy)')
    except Exception:
        rmtree(GIT_DIR)   # thất bại: bỏ .data-git dở dang để thử lại sạch
        raise
    print(f'✓ Đã kết nối {url} ({describe(rep)}): kéo về {len(restored)} file · giữ bản trên máy {len(kept)} file khác repo'
          + (' (' + ', '.join(kept[:5]) + (' …' if len(kept) > 5 else '') + ')' if kept else '')
          + f' · đẩy lên {n} file.')


def cmd_init(a):
    connect(a.url)


def cmd_clone(a):
    connect(a.url)
    print('Chạy python scripts/learner.py show để kiểm tra, rồi mở lại Claude Code.')


def cmd_push(a):
    require_repo()
    n, pulled, kept = commit_and_push(a.message or 'Sao lưu dữ liệu học')
    print(f'✓ Sao lưu {n} file thay đổi · kéo về {pulled} file từ máy khác'
          + (f' · xung đột giữ bản trên máy: {", ".join(kept[:5])}' if kept else '') + ' · đã push')


def cmd_pull(a):
    require_repo()
    n, pulled, kept = commit_and_push(a.message or 'Đồng bộ dữ liệu học')
    print(f'✓ Đồng bộ xong: kéo về {pulled} file · đẩy lên {n} file thay đổi trên máy'
          + (f' · xung đột giữ bản trên máy: {", ".join(kept[:5])}' if kept else ''))


def cmd_check(a):
    """Xem repo có phù hợp làm repo dữ liệu không (không thay đổi gì trên máy)."""
    err = remote_error(a.url)
    if err:
        raise RuntimeError(f'không liên kết được {a.url} — {err}')
    tmp = Path(tempfile.mkdtemp(prefix='ccd-data-check-'))
    try:
        r = subprocess.run(['git', 'clone', '-q', '--bare', a.url, str(tmp / 'r')], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
        if r.returncode != 0:
            raise RuntimeError('tải repo lỗi: ' + (r.stderr or r.stdout).strip()[-400:])
        rep = inspect(tmp / 'r', 'main')
    finally:
        rmtree(tmp)
    if rep['kind'] == 'invalid':
        raise RuntimeError(f'repo {a.url} {describe(rep)}. Dùng một repo private rỗng mới, hoặc repo đã sao lưu bằng data_sync.py.')
    print(json.dumps({**rep, 'summary': describe(rep), 'ok': True}, ensure_ascii=False))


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
    p = sub.add_parser('pull')
    p.add_argument('-m', '--message', default='')
    p = sub.add_parser('clone')
    p.add_argument('url')
    p.add_argument('--force', action='store_true', help='(giữ cho tương thích — không còn cần: khác nhau luôn giữ bản trên máy)')
    p = sub.add_parser('check', help='kiểm tra repo có phù hợp làm repo dữ liệu (rỗng / dữ liệu hợp lệ), không thay đổi gì')
    p.add_argument('url')
    sub.add_parser('status')
    sub.add_parser('info', help='trạng thái dạng JSON (trang web dùng)')
    p = sub.add_parser('reminder')
    p.add_argument('kind', choices=('line', 'slack'))
    p.add_argument('--app-repo', help='owner/repo của repo khung public (mặc định: lấy từ remote origin)')
    a = ap.parse_args()
    try:
        {'init': cmd_init, 'push': cmd_push, 'pull': cmd_pull, 'clone': cmd_clone, 'status': cmd_status,
         'info': cmd_info, 'reminder': cmd_reminder, 'check': cmd_check}[a.cmd](a)
    except RuntimeError as e:
        print('✗ ' + str(e))
        sys.exit(1)


if __name__ == '__main__':
    main()
