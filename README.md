# Ôn thi chứng chỉ Claude Certified với Claude Code

Repo dựng sẵn một "trợ lý ôn thi" chạy trong Claude Code: lập lịch học theo quỹ thời gian của bạn, soạn bài, ra đề quiz / mock theo Exam Guide chính thức, chấm điểm, theo dõi tiến độ, nhắc học. Mỗi chứng chỉ là một **khóa học** trong `courses/<id>/`.

| Khóa | Chứng chỉ | Exam Guide (bản tóm tắt) |
|---|---|---|
| `ccdv-f` (`f`) | Claude Certified Developer – Foundations | [exam-guide.md](courses/ccdv-f/exam-guide.md) |
| `ccdv-p` (`p`) | Claude Certified Developer – Professional | [exam-guide.md](courses/ccdv-p/exam-guide.md) |
| `ccar-f` (`arf`) | Claude Certified Architect – Foundations | [exam-guide.md](courses/ccar-f/exam-guide.md) |
| `ccar-p` (`arp`) | Claude Certified Architect – Professional | [exam-guide.md](courses/ccar-p/exam-guide.md) |

**Hướng dẫn cài đặt đầy đủ, có hình** (công cụ cần cài, khởi tạo, sao lưu dữ liệu, nhắc LINE / Slack): [HUONG-DAN.md](HUONG-DAN.md).

![Cổng web: việc hôm nay và các khóa học](docs/images/02-cong-web.png)

Repo này là **khung dùng chung**: mỗi người clone về và có bộ dữ liệu học riêng trên máy mình (lịch, điểm, bài học, flashcard, hồ sơ). Dữ liệu đó không bao giờ được đưa vào repo này.

## Bắt đầu (lần đầu clone repo)

1. Cần: Git, [Claude Code](https://code.claude.com), Python 3.10+ (`python -m pip install -r requirements.txt`), và PowerShell (Windows có sẵn; macOS / Linux cài [PowerShell 7](https://learn.microsoft.com/powershell/scripting/install/installing-powershell) để có `pwsh`).
2. `git clone <url repo này>` rồi mở Claude Code trong thư mục đó. Claude Code hỏi có tin cậy thư mục không: repo có **hook SessionStart** tự chạy `scripts/learner.py init`, `scripts/status.ps1` và server web cục bộ `scripts/notes_server.py` (chỉ nghe `127.0.0.1`). Đọc `.claude/settings.json` trước nếu muốn kiểm tra.
3. Khởi tạo hồ sơ: trên **cổng web** `courses/index.html` (khung "👋 Bước 1 · Khởi tạo hồ sơ", địa chỉ: `python scripts/notes_server.py --url f`) hoặc gõ **`/hoso`** trong Claude Code:
   - tự mô tả bằng lời: nghề nghiệp, kinh nghiệm, đã dùng Claude tới đâu, điểm mạnh/yếu, lịch bận, mục tiêu;
   - chọn **ngôn ngữ** cho bài học, đề quiz/mock và flashcard (Tiếng Việt / 日本語 / English, chọn riêng từng loại);
   - chọn quỹ thời gian mỗi ngày và múi giờ.

   Hồ sơ lưu ở `learner.md` (được `CLAUDE.md` import mỗi phiên) và `learner.json`, cả hai chỉ nằm trên máy bạn.
4. (Tùy chọn) Đọc PDF Exam Guide chính thức trên Skilljar: link ở `courses/<id>/course.json` → `exam_guide_url` (repo không chứa PDF).
5. Chọn khóa và ngày thi: `/khoa batdau f` (Claude hỏi ngày bắt đầu, ngày thi rồi lập lịch theo quỹ thời gian, chờ bạn xác nhận). Hoặc trên web: mở `courses/index.html` → thẻ khóa → chọn ngày → 🗓 Lập lịch → ✅ Áp dụng.
6. (Tùy chọn) Nếu có tài khoản Skilljar partner: `/skilljar` đọc prep course chính thức và ghi note cho bạn (note là dữ liệu cá nhân).

Đổi ngôn ngữ sau này: `/hoso ngonngu` (chung) hoặc `/hoso ngonngu p quiz=en` (riêng một khóa). Bài, thẻ, đề đã tạo giữ ngôn ngữ cũ.

**Lấy bản mới của repo:** `git pull`. Dữ liệu cá nhân bị `.gitignore` nên không bao giờ conflict — với điều kiện bạn **không sửa file có trong git** (`CLAUDE.md`, skill, script, `COURSE.md`...). Muốn Claude làm khác đi cho riêng bạn thì ghi vào `learner.md`.

## Mỗi ngày

1. Mở Claude Code tại thư mục này (terminal: `cd claude-code-cert` rồi `claude`; VS Code: Open Folder → khung Claude Code — xem [HUONG-DAN.md](HUONG-DAN.md) mục 3.1). Nhiệm vụ hôm nay của mọi khóa và nợ bài (nếu có) tự hiện ra, kèm tổng phút so với quỹ; server web `http://127.0.0.1:8765` tự bật và chạy tiếp cả khi đóng Claude Code (không mở Claude Code thì `python scripts/notes_server.py --ensure`).
2. `/hoc` — bài học của hôm nay (tự chọn khóa có lịch; chỉ định bằng `/hoc f`, `/hoc p`).
3. `/quiz` — làm câu hỏi (mặc định làm trên web, bấm Nộp bài là chấm ngay; trong chat trả lời `1A 2C 3BD ...`, thêm `?` sau câu đoán).
4. `/checkin` — ghi lại buổi học. **Không check-in thì hệ thống tính là nợ bài.**

Ngày mock chạy `/mock <khóa> N` theo lịch, sau đó `/tiendo <khóa> tuan`. Không cần nhớ lệnh: nói "hôm nay học gì", "học xong rồi", "cho mình làm quiz"… Claude tự gọi lệnh tương ứng.

Giao diện web mặc định **日本語**, đổi sang English / Tiếng Việt bằng ô **🌐** góc trên bên phải (chỉ đổi giao diện). Bài học, đề, flashcard, tiêu đề buổi trong lịch giữ ngôn ngữ chọn lúc khởi tạo; chưa có bản đúng ngôn ngữ giao diện thì hiện bản theo thứ tự ngôn ngữ đang chọn > English > 日本語 > Tiếng Việt, kèm nút **🌐 Dịch** để Claude dịch riêng bài đó ([HUONG-DAN.md](HUONG-DAN.md) mục 4.5).

Trên web làm được hết mà không gõ lệnh: mỗi buổi trong lịch có agenda để tick, **✅ Check-in** chỉ hiện khi tick đủ agenda; trang bài học có **📝 Tạo quiz** và **🃏 Tạo flashcard**, đề ra cho buổi nào hiện ở buổi đó; trang khóa có **🗓 Replan** (lịch đề xuất → ✅ Áp dụng / ✗ Bỏ). Các nút gọi Claude (✨ 📝 🃏 ✅ 🗓) chạy ngầm `claude -p` bằng **hạn mức Claude Code của chính bạn** (không cần API key). Chi tiết, có hình: [HUONG-DAN.md](HUONG-DAN.md) mục 4.4.

## Lệnh

Tham số khóa đặt ở đầu và có thể bỏ qua (khi đó tự chọn khóa có lịch hôm nay).

| Lệnh | Ví dụ |
|---|---|
| `/hoso` | `/hoso` · `/hoso xem` · `/hoso sua` · `/hoso ngonngu` · `/hoso ngonngu p quiz=en` · `/hoso thoigian` |
| `/lich` | `/lich` · `/lich mai` · `/lich f T7` · `/lich 13/12` · `/lich nợ` |
| `/checkin` | `/checkin f done 45 hiểu stop_reason, còn mơ hồ cache breakpoint` |
| `/hoc` | `/hoc` · `/hoc f Messages API Mechanics` · `/hoc p flashcards Guardrails` · `/hoc f flashcards pack` |
| `/quiz` | `/quiz` · `/quiz f Tools and MCP 10` · `/quiz p weak 15` · `/quiz f diagnostic` |
| `/mock` | `/mock f 1` · `/mock p full` |
| `/tiendo` | `/tiendo` · `/tiendo all tuan` · `/tiendo p full` · `/tiendo p replan` |
| `/khoa` | `/khoa` · `/khoa batdau f` · `/khoa ngaythi f 2027-01-16` · `/khoa xong f đậu 812` · `/khoa them <id>` |
| `/skilljar` | `/skilljar ds p live` · `/skilljar doc f 5` · `/skilljar doc p tiep dangky` |

`/skilljar` cần tài khoản Skilljar (Claude Partner Network) và extension Claude in Chrome kết nối với trình duyệt đang đăng nhập. Claude chỉ đọc, không nộp checkpoint, chỉ bấm đăng ký course khi bạn thêm `dangky`.

Bỏ lỡ buổi học: `/checkin f 2026-12-05 skip`. Học bù ngày cũ: `/checkin f 2026-12-05 done 45`. Check-in `partial` / `skip` làm trong chat (trên web nút Check-in chỉ hiện khi agenda đã xong).

**Web:** mở `courses/index.html` → danh sách khóa → từng khóa: 📊 kết quả · 📅 lịch · 📚 chủ đề · 📝 đề thi · 🃏 flashcards · 📘 Exam Guide · 🎓 Skilljar (danh mục prep course, đã đọc / chưa). Tạo lại: nút **🔄 Cập nhật trang** đầu trang, hoặc `python scripts/export_notes_html.py`. **Excel:** `courses/<id>/Lich-hoc-*.xlsx`, tự cập nhật sau mỗi `/checkin`.

## Dữ liệu của bạn

| Dùng chung (có trong repo này) | Cá nhân (`.gitignore`, chỉ trên máy bạn) |
|---|---|
| `courses.json` (danh mục khóa, giá trị mặc định) | `learner.json` (quỹ phút, ngôn ngữ, trạng thái + ngày thi từng khóa), `learner.md` (hồ sơ) |
| `courses/<id>/course.json`, `COURSE.md`, `exam-guide.md` (bản tóm tắt + link Skilljar) | `courses/<id>/plan/`, `progress/` (gồm agenda đã tick, đề thuộc buổi nào), `exams/`, `reports/`, `flashcards/` (kể cả bản dịch `*/i18n/`) |
| `courses/<id>/notes/release-updates.md` | các file khác trong `notes/` (bài học, sổ bẫy, tự đánh giá, note Skilljar), `notes/html/` |
| `.claude/` (agent, skill, hook), `scripts/`, `templates/` | PDF tự tải về `docs/`, Excel, `.cache/` (log), `.vscode/`, `.data-git/` |

Thiếu file nào thì hook SessionStart (`python scripts/learner.py init`) tạo lại bản trống. Xem nhanh: `python scripts/learner.py show`. Làm lại từ đầu (xóa toàn bộ dữ liệu cá nhân, có zip sao lưu trước): `python scripts/learner.py reset` (chỉ liệt kê) → `--yes` — chỉ chạy bằng tay, xem [HUONG-DAN.md](HUONG-DAN.md) mục 8.

### Sao lưu và dùng nhiều máy

Dữ liệu cá nhân chỉ nằm trên máy bạn. Để sao lưu hoặc học trên nhiều máy, đưa nó lên **một repo GitHub private của riêng bạn**:

1. Trên GitHub tạo repo mới, chọn **Private**, không thêm README (vd `claude-code-cert-data`).
2. Trên máy đang có dữ liệu:

   ```bash
   python scripts/data_sync.py init https://github.com/<bạn>/claude-code-cert-data.git   # lần đầu
   python scripts/data_sync.py push                                          # các lần sau (/checkin tự chạy nếu đã bật)
   ```

3. Máy khác: clone repo này, mở Claude Code một lần, rồi `python scripts/data_sync.py clone https://github.com/<bạn>/claude-code-cert-data.git`. Từ đó dùng `pull` / `push`.

Làm được trên **cổng web**: repo vừa clone có **Bước 0** để khôi phục dữ liệu; sau đó khung **☁ Sao lưu dữ liệu** để kết nối, sao lưu, lấy về. Repo dữ liệu chưa có hoặc không truy cập được thì không commit gì và hiện cảnh báo. Khi kết nối, repo được kiểm tra trước: rỗng → sao lưu lên; có dữ liệu học hợp lệ → kéo về và đồng bộ (file khác nhau **giữ bản trên máy**); không phù hợp → dừng. `push` / `pull` đều đồng bộ hai chiều, xung đột giữ bản trên máy. `data_sync.py` dùng một repo git riêng ở `.data-git/` trỏ vào cùng thư mục, nên dữ liệu vẫn ở chỗ cũ, không lẫn vào repo này. File bí mật (`.line-secret.json`, `.slack-secret.json`) không bao giờ được sao lưu.

## Nhắc học (tùy chọn)

**Thông báo Windows** (chỉ nhắc khi còn khóa có lịch hôm nay mà chưa check-in; giờ lấy từ `learner.json` → `learner.reminder_time`, đặt bằng `/hoso thoigian`):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-reminder.ps1            # bật
powershell -ExecutionPolicy Bypass -File scripts\setup-reminder.ps1 -Remove    # tắt
```

**LINE / Slack buổi sáng (GitHub Actions)** — chạy trong **repo dữ liệu private** của bạn (cần làm mục "Sao lưu" trước), vì chỉ ở đó mới có lịch và check-in:

```bash
python scripts/data_sync.py reminder line     # hoặc: reminder slack
python scripts/data_sync.py push
```

Rồi vào repo dữ liệu trên GitHub → Settings → Secrets and variables → Actions, thêm `LINE_CHANNEL_ACCESS_TOKEN` + `LINE_USER_ID` (hoặc `SLACK_WEBHOOK_URL`). Workflow lấy code từ repo khung này, ghép dữ liệu của bạn và gửi tin; chạy thử ở tab Actions → Run workflow. Thử trên máy: tạo `.line-secret.json` / `.slack-secret.json` rồi `powershell -ExecutionPolicy Bypass -File scripts\send-line.ps1 -DryRun`.

## Cấu trúc

| Thư mục / file | Nội dung |
|---|---|
| `courses.json` | Danh mục khóa (`id`, `dir`, `order`) và `learner_defaults` |
| `courses/<id>/course.json` | Format đề, domain và trọng số, chủ đề chuẩn, nhóm flashcard |
| `courses/<id>/COURSE.md` | Quy tắc riêng của khóa: bảng domain/chủ đề, ghi chú cho tutor, quy tắc ra đề, mốc mock |
| `courses/<id>/exam-guide.md` | Exam Guide (bản tóm tắt; PDF gốc trên Skilljar: `course.json` → `exam_guide_url`) |
| `courses/<id>/plan/`, `progress/`, `exams/`, `notes/`, `flashcards/`, `reports/` | Dữ liệu học cá nhân (tạo trên máy bạn) |
| `scripts/` | `learner.py` (dữ liệu cá nhân), `data_sync.py` (sao lưu), `status.ps1`, `day.ps1`, `export_*.py`, `notes_server.py` (web), `git_sync.py` (maintainer), `skilljar_index.py` (danh mục Skilljar trong `COURSE.md`), `course.ps1` / `courselib.py` |
| `.claude/` | Agent dùng chung (`ccd-coach`, `ccd-tutor`, `ccd-examiner`, `ccd-grader`), skill (lệnh), hook SessionStart |
| `templates/data-repo/` | Mẫu workflow nhắc học cho repo dữ liệu private |
| `scripts/i18n_ui.json` | Từ điển giao diện web vi → ja / en (nút 🌐); kiểm tra chuỗi thiếu: `python scripts/i18n_check.py` |
| `docs/images/` | Ảnh chụp màn hình dùng trong hướng dẫn (dữ liệu demo, không phải dữ liệu thật) |
| `docs/Claude認定資格_学習支援システム紹介.pptx` | Slide giới thiệu, cài đặt và cách dùng (tiếng Nhật) |
| `.github/workflows/guard.yml` | CI: chặn dữ liệu cá nhân / PDF / secret, thử khởi tạo bản clone sạch |

## Báo lỗi và đề xuất

Repo chỉ nhận thay đổi từ maintainer (pull request từ người ngoài đã bị tắt). Gặp lỗi, Exam Guide có bản mới, hay muốn thêm khóa: mở **Issue** trên GitHub, mô tả việc cần sửa (đừng dán dữ liệu học cá nhân vào issue). Muốn tự tùy biến cho riêng mình thì fork về dùng riêng.

CI `guard.yml` chặn mọi commit có dữ liệu cá nhân, PDF hay note Skilljar; tự kiểm tra bằng `python scripts/git_sync.py check`.

**Maintainer:** bật trên máy mình bằng `python scripts/learner.py maintainer --on` để có khung 🔁 Đồng bộ GitHub trên cổng web (commit / push phần dùng chung qua `scripts/git_sync.py`). Thêm khóa mới bằng `/khoa them <id>`: phần dùng chung của khóa (`course.json`, `COURSE.md`, `exam-guide.md`) là thứ được commit. Cấu hình GitHub: không thêm collaborator, pull request chỉ cho collaborator, chỉ squash merge; sau khi public thì thêm ruleset chặn force-push / xóa `main`, bật secret scanning và "Require approval for all external contributors" cho Actions.

## Giấy phép và bản quyền

- Mã nguồn và tài liệu do dự án viết (`scripts/`, `.claude/`, `templates/`, `CLAUDE.md`, `README.md`, `COURSE.md`, bản tóm tắt trong `exam-guide.md`): **MIT** — xem [LICENSE](LICENSE). Được dùng, sửa, phân phối lại, kể cả thương mại, chỉ cần giữ thông báo bản quyền.
- Exam Guide, câu mẫu, blueprint và nội dung prep course thuộc **Anthropic**, không nằm trong giấy phép MIT. Repo không chứa PDF hay nội dung khóa học Skilljar; chỉ ghi link chính thức (`course.json` → `exam_guide_url`) và bản tóm tắt để học.
- Dự án độc lập, không liên kết hay được Anthropic bảo trợ. "Claude" và "Claude Certified" là thương hiệu của Anthropic.
