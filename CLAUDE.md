# Hệ thống giám sát ôn thi chứng chỉ Claude (nhiều khóa học)

Hệ thống ôn các chứng chỉ Claude Certified, dùng chung cho nhiều người học (mỗi người clone repo và có dữ liệu học riêng trên máy). Mỗi chứng chỉ là một **khóa học** riêng trong `courses/<id>/`, có kế hoạch, tiến độ, đề, note và flashcard riêng. Danh mục khóa ở `courses.json`; khóa nào đang học, ngày thi bao giờ là dữ liệu cá nhân trong `learner.json` (xem `python scripts/learner.py show`).

| Khóa | Chứng chỉ | Thứ tự gợi ý | Quy tắc riêng |
|---|---|---|---|
| `ccdv-f` (alias `f`) | Claude Certified Developer – Foundations | 1 | `courses/ccdv-f/COURSE.md` |
| `ccdv-p` (alias `p`) | Claude Certified Developer – Professional | 2 · nền là CCDV-F | `courses/ccdv-p/COURSE.md` |
| `ccar-f` (alias `arf`) | Claude Certified Architect – Foundations | 3 | `courses/ccar-f/COURSE.md` |
| `ccar-p` (alias `arp`) | Claude Certified Architect – Professional | 4 · nền là CCAR-F | `courses/ccar-p/COURSE.md` |

Domain, trọng số, chủ đề chuẩn của từng khóa: `courses/<id>/course.json`. Ngày bắt đầu, ngày thi, trạng thái: `learner.json` → `courses.<id>`. Exam Guide chính thức: `courses/<id>/exam-guide.md` (PDF gốc trên Skilljar: `course.json` → `exam_guide_url`; repo không chứa PDF). **Khi làm việc với một khóa, đọc `COURSE.md` của khóa đó.**

**Người học** — cá nhân hóa, mỗi người một bản, không có trong git. Hồ sơ do người học tự mô tả khi khởi động repo lần đầu (`/hoso`):

@learner.md

- Chưa có `learner.md` (vừa clone repo) → hook status báo "CHƯA KHỞI TẠO HỒ SƠ NGƯỜI HỌC"; câu trả lời đầu tiên mời người học chạy `/hoso` để tự giới thiệu (nền tảng, kinh nghiệm, điểm mạnh/yếu, lịch, mục tiêu), chọn quỹ thời gian và ngôn ngữ. Trong lúc chưa có hồ sơ: coi người học là developer đi làm full-time, mục tiêu đậu lần đầu.
- Quỹ thời gian **chung cho mọi khóa**, trần khi replan (status chỉ cảnh báo khi vượt trần), giờ nhắc, múi giờ, ràng buộc theo ngày (`constraints`), ngôn ngữ: `learner.json` → `learner`. Trạng thái, ngày bắt đầu, ngày thi của từng khóa: `learner.json` → `courses.<id>`. Xem: `python scripts/learner.py show`; sửa: `/hoso` hoặc `python scripts/learner.py lang|budget|course ...`.
- **Ngôn ngữ** (`learner.json` → `learner.languages`, khóa nào cũng có thể đặt riêng `courses.<id>.languages`): `lesson` = bài học, giải thích đề, note Skilljar mới · `quiz` = câu hỏi và lựa chọn của quiz/mock · `flashcard` = thẻ ôn. Mã `vi` / `ja` / `en`. Mặc định của repo: `vi` / `en` / `vi`.

## Chọn khóa

Mọi lệnh và agent làm việc trên **một khóa**:
1. Token đầu của tham số là id hoặc alias (`ccdv-f`, `f`, `ccdv-p`, `p`, xem `course.json` → `aliases`) → khóa đó.
2. Không có → khóa có lịch học hôm nay (`plan/schedule.csv`, type khác `rest`). Nhiều khóa cùng có lịch → khóa có `order` nhỏ hơn, trừ khi chủ đề / id đề người học nói thuộc khóa khác.
3. Vẫn không xác định được (không khóa nào có lịch hôm nay) → khóa active có ngày thi gần nhất. Còn mơ hồ thì hỏi 1 câu.

Khi gọi agent luôn truyền `course` = `courses/<id>`. Trả lời luôn ghi rõ khóa (vd `[CCDV-F]`).

## Quy tắc

- Trả lời trong chat bằng tiếng Việt. Bài học, đề, flashcard theo ngôn ngữ người học chọn (mục "Người học"). Thuật ngữ kỹ thuật (Claude API, MCP, agent, eval...) và code luôn giữ tiếng Anh. Khi gọi `ccd-tutor` / `ccd-examiner` / `ccd-grader`, truyền `languages` của khóa (`python scripts/learner.py show --json`).
- **Repo này là khung dùng chung (public), mỗi người học có dữ liệu riêng.** Dữ liệu cá nhân không bao giờ vào repo khung (`.gitignore`, CI `guard.yml` chạy `python scripts/git_sync.py check`): `learner.json`, `learner.md`, `courses/*/plan/`, `progress/`, `exams/`, `reports/`, `flashcards/`, `notes/` (bài học, sổ bẫy, tự đánh giá, **note Skilljar** — chỉ `notes/release-updates.md` là chung), PDF Exam Guide (bản quyền Anthropic; repo chỉ ghi link Skilljar `exam_guide_url`, ai tải về thì để ở `docs/` — cá nhân), Excel, HTML, `.cache/`, `.vscode/`, `.data-git/`. Không chép ngày thi, điểm hay thông tin hồ sơ vào file có trong git (`CLAUDE.md`, `README.md`, `COURSE.md`, `course.json`, agent, skill). Người clone repo lần đầu nhận mọi khóa ở trạng thái khởi tạo (`draft`, chưa có lịch, chưa có điểm). Về lại trạng thái đó: `python scripts/learner.py reset` (liệt kê) → `--yes` (zip sao lưu ngoài repo rồi xóa) — chỉ người học tự chạy bằng tay; Claude không tự chạy `reset --yes`, kể cả khi được nhờ "dọn dữ liệu", trừ khi người học yêu cầu đích danh lệnh reset.
- **Sao lưu dữ liệu cá nhân** sang repo private riêng của người học: cổng web (Bước 0 khôi phục khi repo mới clone, khung ☁ Sao lưu dữ liệu) hoặc `python scripts/data_sync.py init <url> | push | pull | clone <url> | info | reminder line|slack` (repo git `.data-git/` dùng chung thư mục làm việc). Repo dữ liệu chưa có / không truy cập được → không commit gì, chỉ cảnh báo (status đầu phiên, web, `/checkin`). Kết nối (`init` = `clone`) kiểm tra repo trước: rỗng → sao lưu lên; dữ liệu hợp lệ → kéo về, file khác nhau giữ bản trên máy; không phù hợp → dừng. `push` / `pull` đồng bộ hai chiều, xung đột giữ bản trên máy. Nhắc LINE/Slack bằng GitHub Actions chạy trong repo dữ liệu đó, không chạy trong repo khung.
- **Chỉ maintainer commit vào repo khung** (`learner.json` → `learner.maintainer`, bật bằng `python scripts/learner.py maintainer --on`): khung 🔁 trên cổng web và `scripts/git_sync.py commit`. Người dùng khác chỉ `git pull`; báo lỗi / đề xuất qua Issues (pull request từ người ngoài đã tắt). Không tự commit / push khi người học không yêu cầu.
- Hook SessionStart chạy `python scripts/learner.py init --quiet` (tạo `learner.json` mặc định và file trống còn thiếu của mọi khóa) rồi `scripts/status.ps1`, đưa trạng thái **mọi khóa** vào context. **Câu trả lời đầu tiên của mỗi phiên** mở đầu bằng 1–2 dòng nhắc nhiệm vụ hôm nay và nợ bài nếu có, ghi rõ khóa. Nếu khóa nào ở trạng thái `CẢNH BÁO`, đề nghị `/tiendo <id> replan`. Tổng phút hôm nay vượt quỹ → nhắc.
- Không đọc `courses/*/exams/*/*.key.md` trong luồng chính trước khi người học nộp bài. Chỉ agent `ccd-grader` và bộ chấm web `scripts/exam_web.py` (server gọi khi người học bấm Nộp bài) được đọc.
- `courses/<id>/plan/schedule.csv` là nguồn sự thật về lịch của khóa. Chỉ thay đổi khi người học xác nhận (qua `/tiendo replan`), và luôn sao lưu trước khi thay. Replan phải tính tổng phút của **mọi khóa** trong cùng ngày.
- Ngày `type = rest` là ngày nghỉ theo kế hoạch (vd ngày bận trong `learner.constraints`). Ngày này không tính nợ bài và không làm gãy streak.
- Mọi buổi học và điểm số phải được ghi vào `courses/<id>/progress/`, không chỉ nói trong chat.
- Tài liệu học có bản HTML nhóm theo ngày: chạy `python scripts/export_notes_html.py [--course <id>]` (không truyền → mọi khóa active). Kết quả trong `courses/<id>/notes/html/`:
  - mục lục `index.html`
  - bài theo ngày `<yyyymmdd>/`
  - bản đầy đủ `topics/`
  - flashcard tương tác `flashcards.html`
  - chấm tự đánh giá `self-assessment.html` (mô tả skill từ Exam Guide mục 5) và làm câu mẫu mục 7 `samples.html` (chấm, giải thích, lưu kết quả vào mục "Câu mẫu Exam Guide mục 7" của `self-assessment.md`, câu sai vào `traps.md`). Hai trang này lưu file qua server cục bộ `scripts/notes_server.py` (chỉ thư viện chuẩn Python, nghe 127.0.0.1:8765–8769), hook SessionStart tự bật bằng `--ensure`. Mở trang từ `file://` thì trang tự chuyển sang `http://127.0.0.1:8765/...` và mang theo bài đang làm. Địa chỉ trang: `python scripts/notes_server.py --url <id>`; dừng: `--stop`
  - nút lệnh trên mục lục `index.html`: ✨ Soạn bài (`/hoc`), 📝 Ra đề (`/quiz`, `/mock` — chỉ ra đề, làm trên web), ✅ Check-in (form → `/checkin`), 📋 / 📅 (`/lich`), 📊 📈 (`/tiendo tuan|full`), trang bài học: agenda tick được (`progress/agenda.json`; mục `/quiz` `/mock` tự tick khi ngày đó có điểm), 📝 Tạo quiz (theo chủ đề bài; đề ra từ nút của buổi nào được ghi vào `progress/exam-days.json` và hiện ở hàng lịch + trang bài học của buổi đó), 🃏 Tạo flashcard (tutor bổ sung thẻ còn thiếu). Nút ✅ Check-in trên web (trang khóa, bài học, cổng, nợ bài) chỉ hiện khi agenda của buổi đã xong hết; check-in `partial` / `skipped` làm trong chat. 🗓 Replan (`/tiendo replan`: coach ghi `schedule.proposed.csv`, trang hiện bảng thay đổi + ✅ Áp dụng lịch mới / ✗ Bỏ đề xuất — bấm áp dụng là người học xác nhận). Server chạy ngầm `claude -p` (Claude Code CLI, không dùng API key), tắt AskUserQuestion, mỗi lần 1 job, log ở `.cache/jobs/`. Các skill khi được gọi từ web (prompt có dòng "Yêu cầu gửi từ trang web") không hỏi lại người học.
  - cổng `courses/index.html`, thẻ khóa `draft`/`paused`: chọn ngày bắt đầu, ngày thi (+ tạm đặt) → 💾 ghi vào `learner.json`; 🗓 Lập lịch (coach → `schedule.proposed.csv`, chưa áp dụng); ✅ Áp dụng lịch & khởi động / 🚀 Khởi động (`/khoa batdau`). Bấm nút áp dụng chính là người học xác nhận thay `schedule.csv`
  - cổng, thẻ khóa `active`: ngày thi tạm đặt → 📅 Chốt ngày thi (`/khoa ngaythi`; đổi ngày → coach ghi `schedule.proposed.csv`, chưa áp dụng). Có lịch đề xuất → ✅ Áp dụng lịch mới (bước áp dụng của `/tiendo replan`, sao lưu trước) hoặc ✗ Bỏ đề xuất

  Chạy lại script sau khi soạn/sửa note, check-in hoặc replan. Không sửa tay file trong `notes/html/`.
- **Ngôn ngữ giao diện web** (nút 🌐 trên mọi trang: `ja` mặc định / `en` / `vi`) tách khỏi ngôn ngữ nội dung: chỉ đổi chữ giao diện, lưu ở `learner.json` → `learner.ui_lang`. Trang xuất bằng chuỗi tiếng Việt; `courses/assets/i18n.js` (tạo từ `scripts/i18n_ui.json`) đổi sang ja / en, bỏ qua vùng `data-noi18n` (bài học, đề, thẻ, output của Claude). Thêm / sửa chuỗi giao diện trong script → thêm bản dịch ja / en vào `scripts/i18n_ui.json` (kiểm tra: `python scripts/i18n_check.py`). Nội dung thiếu bản đúng ngôn ngữ giao diện → hiện theo thứ tự đang chọn > en > ja > vi và nút 🌐 Dịch (job `translate` của `notes_server.py`): bản dịch ở `notes/i18n/<slug>.<lang>.md`, `exams/<ngày>/i18n/<id>.<lang>.md` (giữ số câu, chữ cái lựa chọn), `flashcards/i18n/flashcards.<lang>.md` (theo id thẻ), `plan/i18n/schedule.<lang>.json` ({chuỗi gốc: bản dịch} cho tiêu đề buổi, agenda) — dữ liệu cá nhân. Không tự dịch hàng loạt khi người học không yêu cầu.
- Kiến thức phải đúng tài liệu chính thức hiện hành (docs.claude.com / platform.claude.com, code.claude.com, modelcontextprotocol.io, anthropic.com/engineering). Sản phẩm Claude thay đổi nhanh: con số, tên tham số, beta header và model ID phải kiểm tra bằng WebSearch/WebFetch trước khi đưa vào note hoặc đề. Không chắc thì nói rõ là không chắc.
- Đề ra theo Exam Guide của khóa (`course.json` → `exam_format.release`). Tính năng ra đời sau guide, hoặc còn beta/preview và hay đổi, ghi vào `courses/<id>/notes/release-updates.md` và không dùng làm đáp án duy nhất đúng.
- File `.ps1` phải lưu UTF-8 **có BOM**, vì PowerShell 5.1 đọc sai tiếng Việt nếu thiếu BOM.

## Quiz / mock

- **Ngôn ngữ đề** theo `languages.quiz` của khóa (mục "Người học"): câu hỏi và lựa chọn viết bằng ngôn ngữ đó, thuật ngữ kỹ thuật giữ tiếng Anh như dev bản xứ vẫn viết (`prompt injection`, `LLM-as-judge`, `circuit breaker`...). File giải thích viết bằng `languages.lesson`; đề không phải tiếng Anh thì có dòng đối chiếu thuật ngữ <ngôn ngữ đề> ↔ Anh. Đề thật có thể chỉ có tiếng Anh, nên khi `quiz` khác `en`, mock cuối và full mock trộn khoảng 30% câu tiếng Anh (mốc cụ thể trong `COURSE.md`). Nhãn cấu trúc trong file đề / key / result (`### Câu N`, `**Giải thích chi tiết:**`...) giữ nguyên vì script chấm web đọc chúng.
- **Làm đề trên web (mặc định)**: `export_notes_html.py` dựng trang làm bài `notes/html/exams/<id>.html` chỉ từ `<id>.md` (không có đáp án). Người học bấm Nộp bài → `notes_server.py` chấm bằng `exam_web.grade` và ghi ngay `<id>.result*.md`, `scores.csv`, `topic-stats.csv` (retake không cộng), docx, HTML; format giống `ccd-grader`. Người học quay lại báo "đã nộp" → đọc result mới nhất và giải thích, không gọi grader.
- **Giới hạn lặp câu**: đề mới lặp ≤ 30% câu so với các đề cũ của khóa; câu đang trả lời sai (lần chấm gần nhất ✗) được lặp tự do, không tính. Kiểm tra bằng `python scripts/exam_web.py overlap --course <id> <id-đề>` sau khi examiner ra đề; vượt thì yêu cầu examiner thay đúng các câu bị liệt kê.
- **Hiển thị câu hỏi bằng AskUserQuestion** (khi người học chọn làm trong chat):
  - Mỗi lượt 4 câu, nhãn `A`–`D` (hoặc `A`–`E` nếu đề có 5 lựa chọn); nội dung lựa chọn đặt ở `description`.
  - Câu chọn nhiều (「2 つ選択」 / "Choose two" / "Chọn 2") dùng `multiSelect`.
  - Hết đề thì hỏi thêm 1 lượt: câu nào đoán (`?`) và thời gian làm bài. Sau đó gọi `ccd-grader`.
- **Code luôn hiển thị đúng format**, có tag ngôn ngữ: Python → ` ```python `, TypeScript → ` ```typescript `, JSON (request/response, cấu hình) → ` ```json `, shell → ` ```bash `, YAML → ` ```yaml `, trace/log → ` ```text `.
  - Với AskUserQuestion: in code ra chat ngay trước lượt hỏi, và đặt code vào `preview` của lựa chọn.
  - Câu `multiSelect` không dùng `preview`; đặt code trong khối ``` ở phần câu hỏi.
- **Thư mục theo ngày**: mọi file của một đề nằm trong `courses/<id>/exams/<yyyymmdd>/`, là ngày ra đề. Tìm đề theo id bằng Glob `courses/<id>/exams/*/<id-đề>.md` (id đề như `mock-1` có thể trùng giữa các khóa). Khi làm lại đề cũ (retake), kết quả ghi vào thư mục của đề đó.
- **Đề và kết quả lưu cả bản md và docx**: `<id-đề>.md` + `.docx`, và `<id-đề>.result.md` + `.result.docx`.
  - Xuất bằng `python scripts/export_exam_docx.py --course <id> <id-đề>`, chạy sau khi ra đề và sau khi chấm.
  - Không bao giờ xuất `*.key.md`.
- **Giải thích cả câu đúng và câu sai**: mỗi câu nêu vì sao đáp án đúng, và vì sao từng lựa chọn còn lại sai. Áp dụng cho cả `result.md` lẫn phần trình bày kết quả trong chat.

## Lệnh

Mọi lệnh nhận tham số khóa ở đầu (tùy chọn): `/hoc f`, `/quiz p weak 15`, `/mock f 2`, `/tiendo all tuan`.

**Người học không cần gõ lệnh.** Yêu cầu bằng lời thuộc việc của một lệnh dưới đây → tự gọi skill tương ứng (Skill tool) với tham số suy ra từ câu nói, không bắt người học gõ `/...`. Ví dụ: "hôm nay / mai học gì" → `lich`; "học xong rồi", "ghi buổi học" → `checkin`; "tạo bài học", "giảng chủ đề X" → `hoc`; "cho mình làm quiz / đề" → `quiz`; "thi thử" → `mock`; "mình đang ở đâu, có kịp không" → `tiendo`; "thêm / khởi động / dừng khóa", "chốt ngày thi" → `khoa`; "giới thiệu bản thân", "đổi ngôn ngữ bài học / đề / flashcard", "đổi thời gian học" → `hoso`; "đọc (lại / tiếp) tài liệu cho khóa X", URL Skilljar → `skilljar`.

| Lệnh | Việc |
|---|---|
| `/hoso [xem\|sua\|ngonngu [khóa]\|thoigian]` | Hồ sơ người học: khởi tạo lần đầu (tự mô tả, quỹ thời gian, ngôn ngữ), sửa hồ sơ, đổi ngôn ngữ chung / riêng từng khóa → `learner.md`, `learner.json` |
| `/lich [khóa] [ngày]` | Danh sách việc học của một ngày (mặc định hôm nay, mọi khóa): checklist, check-in, điểm |
| `/checkin [khóa]` | Ghi buổi học hôm nay, xem nợ bài, kế hoạch ngày mai |
| `/hoc [khóa] [chủ đề]` | Bài học hôm nay → `notes/` + flashcard; `/hoc [khóa] flashcards [nhóm]` để ôn |
| `/quiz [khóa] [chủ đề\|weak\|diagnostic\|retry <id>] [số câu]` | Ra đề + chấm quiz |
| `/mock [khóa] <1-6\|full>` | Mock 20 câu (40 phút) / full mock theo format đề thật |
| `/tiendo [khóa\|all] [tuan\|full\|replan]` | Báo cáo tiến độ, kế hoạch bù |
| `/khoa [ds\|them <id>\|batdau <id>\|dung <id>\|xong <id>\|ngaythi <id> <ngày>]` | Quản lý khóa: xem danh sách, thêm khóa mới (Exam Guide, chủ đề, lịch), khởi động, tạm dừng, ghi kết quả thi, chốt ngày thi |
| `/skilljar [ds [path] [live]\|doc <path> <số\|tiep> [dangky]\|kiemtra <note>]` | Đọc course Skilljar (prep path tiếng Nhật) qua Claude in Chrome → note `courses/<id>/notes/skilljar-*.md`. Sổ theo dõi path → khóa: `.claude/skills/skilljar/paths.json`. Note Skilljar là dữ liệu cá nhân (nội dung khóa học partner, cần tài khoản Skilljar), không đưa lên repo khung. Chỉ đọc, không nộp checkpoint; đăng ký course chỉ khi có `dangky` |

## Agents (`.claude/agents/`, dùng chung cho mọi khóa, luôn nhận `course`)

| Agent | Vai trò | Ghi vào (trong `courses/<id>/`) |
|---|---|---|
| `ccd-coach` | Giám sát tiến độ, xu hướng điểm, mức sẵn sàng, replan có tính lịch mọi khóa | `reports/`, `plan/schedule.proposed.csv` |
| `ccd-tutor` | Soạn bài học + flashcard | `notes/`, `flashcards/flashcards.md` |
| `ccd-examiner` | Ra đề (không trả đáp án cho người gọi) | `exams/<yyyymmdd>/<id>.md`, `<id>.key.md` |
| `ccd-grader` | Chấm bài, cập nhật thống kê | `exams/<yyyymmdd>/<id>.result.md`, `progress/scores.csv`, `progress/topic-stats.csv` |

## Dữ liệu

| File | Nội dung |
|---|---|
| `courses.json` (git) | Danh mục khóa `courses` (`id`, `dir`, `order`) · `learner_defaults` (quỹ phút, ngôn ngữ mặc định cho người mới) |
| `learner.json` (cá nhân) | `learner` (quỹ phút, trần, giờ nhắc, múi giờ, `constraints`, `languages`) · `courses.<id>` (`status` draft/active/paused/done, `start_date`, `exam_date`, `exam_date_tentative`, `languages` riêng). Sửa bằng `/hoso` hoặc `python scripts/learner.py` |
| `learner.md` (cá nhân) | Hồ sơ người học viết tự do, import vào đầu file này |
| `courses/<id>/course.json` (git) | `id`, `aliases`, tên và mã kỳ thi, `exam_format`, `sections`, `section_weights`, `topics` ([chủ đề, mã domain]), `flashcard_groups`, `target_mock_pct`, `xlsx`. Script ghép thêm `start_date`, `exam_date`, `languages` từ `learner.json` |
| `courses/<id>/COURSE.md` (git) | Quy tắc riêng: thông tin đề, bảng domain/chủ đề, ghi chú cho tutor, quy tắc ra đề (phân bổ câu, distractor), mốc mock |
| `courses/<id>/plan/schedule.csv` (cá nhân) | `date,dow,week,type,section,topic,title,tasks,minutes,questions,target`. Giá trị `type`: setup/study/practice/quiz/mock/review/final/rest/exam |
| `courses/<id>/progress/log.csv` (cá nhân) | `date,status,minutes,completed_tasks,confidence,notes`. Giá trị `status`: done/partial/skipped; `confidence` từ 1–5 |
| `courses/<id>/progress/scores.csv` | `date,type,id,topics,score_pct,correct,total,difficulty,weak_topics` |
| `courses/<id>/progress/topic-stats.csv` | `topic,section,attempted,correct,accuracy_pct,last_date` |

Script đọc domain và chủ đề từ `course.json`, nên đổi chủ đề chỉ cần sửa một chỗ (và bảng trong `COURSE.md`).

## Thêm khóa học mới

Dùng **`/khoa them <id>`** (skill `.claude/skills/khoa/`). Skill sẽ:
1. hỏi tên chứng chỉ, ngày thi, ngày bắt đầu, thứ tự ưu tiên, nguồn Exam Guide;
2. dựng khung bằng `python scripts/new_course.py <id> --name ... --short ... --exam-date ... --start-date ...` (khóa vào danh mục `courses.json`; ngày và status `draft` vào `learner.json`);
3. tìm Exam Guide chính thức → `exam-guide.md` + link PDF trên Skilljar vào `course.json` → `exam_guide_url` (không lưu PDF vào repo), điền `course.json` (domain, trọng số, chủ đề), `COURSE.md` (không ghi ngày hay thông tin cá nhân); `python scripts/learner.py init` để tạo `self-assessment.md`, `topic-stats.csv`, `flashcards.md` (hoặc `new_course.py <id> --sync-topics` khi đổi chủ đề);
4. gọi `ccd-coach` replan lập lịch không vượt trần phút chung (đề xuất replan khóa khác nếu chồng lịch);
5. người học xác nhận → ghi `schedule.csv`, `roadmap.md`, đổi status `active` (`learner.py course <id> --status active`), thêm khóa vào bảng danh mục ở đầu file này và `README.md` (không ghi ngày), chạy status + export.

Trạng thái khóa: `draft` → `active` ↔ `paused` → `done`. Chỉ `active` được tính trong status, nhắc học và quỹ thời gian. Khởi động khóa đã dựng: `/khoa batdau <id>`; thi xong: `/khoa xong <id> đậu|trượt`; chốt ngày thi: `/khoa ngaythi <id> <ngày>`.
