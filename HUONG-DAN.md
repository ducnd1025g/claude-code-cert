# Hướng dẫn cài đặt và sử dụng

Hướng dẫn từng bước cho người mới: cài công cụ → clone repo → khởi tạo hồ sơ → học mỗi ngày → sao lưu dữ liệu sang repo private → nhắc học qua LINE / Slack. Tổng quan và danh sách lệnh: [README.md](README.md).

## Mục lục

1. [Mô hình: repo khung + dữ liệu của bạn](#1-mô-hình-repo-khung--dữ-liệu-của-bạn)
2. [Công cụ cần cài](#2-công-cụ-cần-cài)
3. [Clone repo và chạy lần đầu](#3-clone-repo-và-chạy-lần-đầu) (3.1 [Mỗi lần học: mở Claude Code trong thư mục repo](#31-mỗi-lần-học-mở-claude-code-trong-thư-mục-repo))
4. [Khởi tạo hồ sơ và khóa học](#4-khởi-tạo-hồ-sơ-và-khóa-học) (4.5 [Ngôn ngữ giao diện và bản dịch](#45-ngôn-ngữ-giao-diện-và-bản-dịch--nút-))
5. [Sao lưu dữ liệu sang repo private](#5-sao-lưu-dữ-liệu-sang-repo-private)
6. [Nhắc học: Windows, LINE, Slack](#6-nhắc-học-windows-line-slack)
7. [Cập nhật bản mới](#7-cập-nhật-bản-mới)
8. [Làm lại từ đầu (reset dữ liệu)](#8-làm-lại-từ-đầu-reset-dữ-liệu)
9. [Gỡ lỗi thường gặp](#9-gỡ-lỗi-thường-gặp)

---

## 1. Mô hình: repo khung + dữ liệu của bạn

```text
github.com/ducnd1025g/claude-code-cert  (public, chỉ đọc)      github.com/<bạn>/claude-code-cert-data  (PRIVATE, của riêng bạn)
  code, agent, skill, khóa học, Exam Guide tóm tắt                learner.json, learner.md, lịch, check-in,
                │ git clone / git pull                             điểm, đề, bài học, flashcard, note Skilljar
                ▼                                                  + workflow nhắc LINE / Slack mỗi sáng
        Thư mục trên máy bạn  ──── python scripts/data_sync.py push / pull ────►
```

- **Repo khung** (repo này): bạn chỉ `git clone` và `git pull`. Không commit vào đây (bạn cũng không có quyền push).
- **Dữ liệu học** được tạo ngay trong thư mục clone, nhưng bị `.gitignore` loại khỏi repo khung, nên `git pull` không bao giờ đụng tới.
- **Repo dữ liệu private** (tùy chọn, mục 5): để sao lưu, học trên nhiều máy, và chạy nhắc LINE / Slack bằng GitHub Actions.

## 2. Công cụ cần cài

| Công cụ | Bắt buộc? | Dùng để | Kiểm tra |
|---|---|---|---|
| **Git** (Windows: [Git for Windows](https://git-scm.com/download/win)) | Bắt buộc | clone / pull repo; Claude Code trên Windows cũng cần Git Bash | `git --version` |
| **Claude Code** + gói Claude Pro / Max (hoặc tài khoản Claude Console) | Bắt buộc | toàn bộ lệnh `/hoc`, `/quiz`... và các nút trên trang web | `claude --version` |
| **Python 3.10+** và 3 thư viện trong `requirements.txt` | Bắt buộc | script xuất HTML / Excel / docx, server web cục bộ, `learner.py`, `data_sync.py` | `python --version` |
| **PowerShell** | Bắt buộc | báo cáo tiến độ (`status.ps1`), nhắc học, gửi LINE / Slack. Windows có sẵn (5.1); macOS / Linux cài **PowerShell 7** (`pwsh`) | `pwsh --version` |
| **GitHub CLI** (`gh`) | Nên có | tạo repo dữ liệu private, đặt secret LINE / Slack bằng lệnh | `gh --version` |
| **Google Chrome** + extension **Claude in Chrome** | Tùy chọn | `/skilljar` đọc prep course trên Skilljar (cần tài khoản Claude Partner Network) | |
| Tài khoản **LINE** hoặc **Slack** | Tùy chọn | nhận tin nhắc học buổi sáng | |

### Cài trên Windows

```powershell
# Git, Python, GitHub CLI (winget có sẵn trên Windows 10/11)
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id GitHub.cli -e

# Claude Code (bộ cài chính thức) — mở lại PowerShell sau khi cài
irm https://claude.ai/install.ps1 | iex
```

### Cài trên macOS

```bash
brew install git python gh
brew install --cask powershell          # cung cấp lệnh pwsh
curl -fsSL https://claude.ai/install.sh | bash
```

### Cài trên Linux (Ubuntu / Debian)

```bash
sudo apt install -y git python3 python3-pip
# PowerShell 7 và gh: theo hướng dẫn chính thức của Microsoft và GitHub cho bản phân phối của bạn
curl -fsSL https://claude.ai/install.sh | bash
```

Lệnh cài Claude Code có thể thay đổi; nguồn chính thức: <https://code.claude.com/docs/en/setup>. Lần đầu chạy `claude`, đăng nhập bằng tài khoản Claude (Pro / Max) hoặc Claude Console.

## 3. Clone repo và chạy lần đầu

```bash
git clone https://github.com/ducnd1025g/claude-code-cert.git
cd claude-code-cert
python -m pip install -r requirements.txt     # macOS / Linux: python3 -m pip ...
claude
```

Khi mở Claude Code lần đầu trong thư mục:

1. Claude Code hỏi có **tin cậy thư mục** không. Repo có hook SessionStart (`.claude/settings.json`) tự chạy 3 việc mỗi khi mở phiên:
   - `python scripts/learner.py init`: tạo `learner.json` mặc định và các file học trống (lịch, tiến độ, flashcard) cho mọi khóa;
   - `scripts/status.ps1`: đọc tiến độ, đưa nhiệm vụ hôm nay vào phiên;
   - `scripts/notes_server.py --ensure`: bật server web cục bộ ở `http://127.0.0.1:8765` (chỉ nghe trên máy bạn).
2. Dòng trạng thái báo **"Chưa có hồ sơ người học → /hoso hoặc cổng web"** và mọi khóa đang `draft` — đúng trạng thái khởi tạo.

Kiểm tra nhanh (ngoài Claude Code):

```bash
python scripts/learner.py show
```

### 3.1 Mỗi lần học: mở Claude Code trong thư mục repo

Claude Code phải mở **đúng thư mục đã clone** (thư mục có `CLAUDE.md`). Mở ở thư mục khác thì hook, skill (`/hoc`, `/quiz`...) và hồ sơ người học đều không được nạp.

| Cách | Làm |
|---|---|
| **Terminal** | Windows: mở thư mục `claude-code-cert` trong Explorer → chuột phải chỗ trống → **Open in Terminal** (Mở trong Terminal); hoặc mở PowerShell / Terminal rồi `cd` tới thư mục. macOS / Linux: mở Terminal rồi `cd`. Sau đó gõ `claude` |
| **VS Code** | **File → Open Folder…** chọn `claude-code-cert` (hoặc `code claude-code-cert` trong terminal) → mở khung Claude Code (biểu tượng Claude ở thanh bên / góc trên, hoặc Command Palette → *Claude Code*). Cần cài extension Claude Code |
| **JetBrains, ứng dụng desktop** | Chọn thư mục `claude-code-cert` làm project / thư mục làm việc |

```bash
cd "<nơi bạn clone>/claude-code-cert"
claude
```

Mở xong, hook tự làm:

- **nhiệm vụ hôm nay** của mọi khóa và nợ bài hiện ở câu trả lời đầu tiên;
- **server web** `http://127.0.0.1:8765` được bật. Server chạy nền: **đóng Claude Code vẫn chạy**, chỉ dừng khi tắt máy / đăng xuất hoặc `python scripts/notes_server.py --stop`.

Hôm nào chỉ muốn làm bài trên web mà không mở Claude Code (vd mới bật máy):

```bash
python scripts/notes_server.py --ensure      # bật server (đang chạy thì thôi)
python scripts/notes_server.py --url f       # in địa chỉ các trang của khóa f
```

rồi mở `http://127.0.0.1:8765/` trên trình duyệt. Server chưa chạy thì trang báo "chưa bật chế độ lưu": vẫn đọc được bài, nhưng chưa nộp bài / bấm nút được. Các nút ✨ 📝 🃏 ✅ 🗓 trên web vẫn cần Claude Code CLI đã đăng nhập trên máy (server gọi `claude -p`), nhưng không cần mở cửa sổ Claude Code.

## 4. Khởi tạo hồ sơ và khóa học

### 4.1 Hồ sơ người học — trên web hoặc `/hoso`

Giao diện web mặc định là **日本語**; đổi sang English / Tiếng Việt ở ô **🌐** góc trên bên phải (mục 4.5). Ảnh trong hướng dẫn này chụp với giao diện Tiếng Việt.

**Cách 1 · trên web (không tốn hạn mức Claude):** mở **cổng** `http://127.0.0.1:8765/index.html` (địa chỉ chính xác: `python scripts/notes_server.py --url f`; server tự bật khi mở Claude Code, hoặc chạy `python scripts/notes_server.py --ensure`). Khung **👋 Bước 1 · Khởi tạo hồ sơ** ở đầu trang: điền các mục mô tả bản thân (bỏ trống mục nào cũng được), chọn ngôn ngữ bài học / đề / flashcard, quỹ phút, trần replan, giờ nhắc, múi giờ → **💾 Lưu hồ sơ**. Sau này sửa ở khung **👤 Hồ sơ người học** cuối trang.

![Cổng web lúc vừa clone: Bước 0 khôi phục dữ liệu, Bước 1 khởi tạo hồ sơ](docs/images/01-khoi-tao.png)

*Repo vừa clone: Bước 0 (đã có dữ liệu trên repo private → khôi phục) và Bước 1 (khởi tạo hồ sơ). Hai bước này chỉ hiện khi máy chưa có hồ sơ.*

**Cách 2 · trong Claude Code:** gõ `/hoso` (hoặc nói "mình muốn giới thiệu bản thân"):

1. **Tự mô tả bằng lời**, một tin nhắn: nghề nghiệp, số năm kinh nghiệm, công nghệ đang dùng; đã dùng Claude / Claude Code / Claude API tới đâu; điểm mạnh, điểm yếu; giờ học được trong ngày, ngày bận / nghỉ sắp tới; chứng chỉ muốn thi và ngày dự kiến.
2. Chọn **ngôn ngữ** (mã `vi` / `ja` / `en`):
   - bài học — note, giải thích đề;
   - đề quiz / mock — câu hỏi và lựa chọn (gợi ý: ngôn ngữ sẽ chọn khi thi thật; khác `en` thì mock cuối tự trộn ~30% câu tiếng Anh);
   - flashcard.
3. Chọn **quỹ thời gian** (ngày thường / cuối tuần) và múi giờ.

Kết quả: `learner.md` (hồ sơ, được nạp vào mọi phiên) và `learner.json`. Xem lại: `/hoso xem`. Đổi ngôn ngữ: `/hoso ngonngu`. Đổi thời gian học: `/hoso thoigian`.

### 4.2 Chọn khóa và lập lịch — `/khoa batdau`

```text
/khoa                 # xem 4 khóa có sẵn
/khoa batdau f        # CCDV-F: Claude hỏi ngày bắt đầu, ngày thi → lập lịch theo quỹ thời gian → chờ bạn xác nhận
```

Hoặc trên web: `python scripts/notes_server.py --url f` in địa chỉ trang → mở **cổng** `http://127.0.0.1:8765/index.html` → thẻ khóa → chọn ngày → **🗓 Lập lịch** → xem lịch đề xuất → **✅ Áp dụng lịch & khởi động**.

Học nhiều khóa cùng lúc: lịch tự tính tổng phút của mọi khóa, không vượt quỹ thời gian chung.

![Cổng web sau khi khởi tạo: việc hôm nay và thẻ các khóa](docs/images/02-cong-web.png)

*Cổng web sau khi khởi tạo: bảng việc hôm nay (agenda đã tick bao nhiêu mục; tick đủ thì hiện nút ✅ Check-in); thẻ khóa đang học (chốt ngày thi, lịch đề xuất chờ áp dụng, link tới lịch, chủ đề, đề, flashcard) và thẻ khóa draft (chọn ngày → 💾 Lưu ngày → 🗓 Lập lịch → 🚀 Khởi động). Nút **🔄 Cập nhật trang** cạnh ngày cập nhật xuất lại trang từ dữ liệu mới nhất.*

### 4.3 (Tùy chọn) Exam Guide gốc và Skilljar

- PDF Exam Guide chính thức: link Skilljar trong `courses/<id>/course.json` → `exam_guide_url`. Tải về để đọc thì để ở `courses/<id>/docs/` (không bị commit).
- Có tài khoản Skilljar partner: cài extension **Claude in Chrome**, đăng nhập Skilljar trên Chrome, rồi `/skilljar ds f live` → `/skilljar doc f 1`. Claude đọc từng màn và ghi note vào `courses/<id>/notes/skilljar-*.md` (dữ liệu cá nhân).
- Trang **🎓 Skilljar** của mỗi khóa (thanh điều hướng trên cùng) liệt kê các course trong prep path: tên tiếng Anh / tiếng Nhật, link, số màn, và **đã đọc / chưa đọc** (có file note = đã đọc). Danh mục course lấy từ `.claude/skills/skilljar/paths.json`; cùng danh mục đó được ghi vào mục "Tài liệu Skilljar" cuối `COURSE.md` bằng `python scripts/skilljar_index.py`.

![Trang Skilljar của khóa CCDV-F](docs/images/04-skilljar.png)

*Trang 🎓 Skilljar: danh mục prep course và trạng thái đã đọc của bạn.*

### 4.4 Mỗi ngày

Bắt đầu bằng việc mở Claude Code trong thư mục repo (mục 3.1).

```text
(mở Claude Code)  → nhiệm vụ hôm nay tự hiện
/hoc              → bài học hôm nay
/quiz             → làm đề (trên web: bấm Nộp bài là chấm ngay)
/checkin          → ghi buổi học (không check-in = nợ bài)
```

Mọi việc trên cũng bấm được trên web, không cần gõ lệnh. Các nút ✨ 📝 🃏 ✅ 🗓 chạy ngầm Claude Code (`claude -p`) bằng hạn mức của bạn; tick agenda, ✅ Áp dụng / ✗ Bỏ đề xuất và 🔄 Cập nhật trang thì không.

**Trang của khóa** (cổng → tên khóa) — thanh trên cùng dẫn tới Lịch, Chủ đề, Kết quả, Đề thi, Flashcards, Exam Guide, Tự đánh giá, Câu mẫu, Skilljar. Mỗi buổi trong lịch:

| Nút / mục | Việc |
|---|---|
| **✨ Soạn bài** | buổi học chưa có bài → tutor soạn bài + flashcard (`/hoc`) |
| **📝 Ra đề** | buổi có `/quiz` / `/mock` → ra đề, làm trên web. Đề đã ra hiện thành **✍️ Làm bài: <id>**, chấm xong thành **✅ <id> điểm%** |
| **Agenda x/n** | các mục nhiệm vụ của buổi, tick khi làm xong. Mục `/quiz` / `/mock` tự tick khi đề của buổi đã có kết quả |
| **✅ Check-in** | chỉ hiện khi agenda đã tick đủ → form trạng thái, số phút, mức hiểu, ghi chú (`/checkin`). Check-in làm dở (`partial`) hay bỏ buổi (`skipped`) thì làm trong chat |
| **📋** | lịch chi tiết của ngày (`/lich`) |

Đầu trang có **📅 Lịch hôm nay**, **📊 Tiến độ tuần**, **📈 Tiến độ toàn bộ** (`/tiendo`) và **🗓 Replan**: Claude lập lịch bù (có thể ghi thêm yêu cầu, vd "dồn bài sang cuối tuần") vào `schedule.proposed.csv`. Lịch hiện tại chưa đổi; trang hiện khung **Lịch đề xuất** với bảng các ngày thay đổi (Trước / Sau) → **✅ Áp dụng lịch mới** (bản cũ được sao lưu) hoặc **✗ Bỏ đề xuất**.

![Trang của khóa CCDV-F: tiến độ, lịch đề xuất và lịch theo ngày](docs/images/03-trang-khoa.png)

*Trang của một khóa: trạng thái tiến độ, nút 🗓 Replan và khung lịch đề xuất chờ áp dụng; trong lịch, buổi hôm nay (tô màu) có link bài học, đề của buổi và agenda 1/3 — nút ✅ Check-in còn ẩn.*

**Trang bài học** (📖 Bài học trong lịch) — đầu trang là nhiệm vụ của buổi:

- agenda tick được (đồng bộ với trang khóa); tick đủ thì hiện nút **✅ Check-in**;
- **Đề của buổi**: đề đã ra cho buổi này (kể cả đề ra trước ngày học, vd học trước bài ngày mai);
- **📝 Tạo quiz**: buổi có `/quiz` thì ra đúng đề đó, không có thì ra 10 câu theo chủ đề bài;
- **🃏 Tạo flashcard**: tutor so bài với `flashcards.md`, chỉ thêm thẻ cho ý chưa có thẻ.

![Trang bài học: agenda, đề của buổi, nút tạo quiz / flashcard](docs/images/06-bai-hoc.png)

*Trang bài học: agenda 1/3 (chưa hiện nút Check-in), đề của buổi, nút 📝 Tạo quiz và 🃏 Tạo flashcard.*

Đề tạo từ nút của buổi nào được ghi vào `progress/exam-days.json` (đề thuộc buổi nào); agenda đã tick ở `progress/agenda.json`. Cả hai là dữ liệu cá nhân, được sao lưu như phần còn lại (mục 5).

### 4.5 Ngôn ngữ giao diện và bản dịch — nút 🌐

Hai loại ngôn ngữ, chọn riêng:

| | Chọn ở đâu | Đổi thì |
|---|---|---|
| **Giao diện web** (nút, tiêu đề, thông báo) | ô **🌐** góc trên bên phải mọi trang: **日本語** (mặc định) · **English** · **Tiếng Việt** | đổi ngay, không tải lại trang, không tốn hạn mức Claude. Lưu trong trình duyệt và `learner.json` → `learner.ui_lang` |
| **Nội dung** (bài học, đề quiz / mock, flashcard, tiêu đề buổi và agenda trong lịch) | lúc khởi tạo hồ sơ (`/hoso`, mục 4.1); đổi sau bằng `/hoso ngonngu` | chỉ áp dụng cho nội dung tạo sau; **đổi giao diện không đổi nội dung** |

Khi giao diện đang chọn một ngôn ngữ mà bài học / đề / bộ flashcard chưa có bản ngôn ngữ đó:

- trang hiện bản có sẵn theo thứ tự ưu tiên **ngôn ngữ đang chọn > English > 日本語 > Tiếng Việt**;
- đầu nội dung có thanh **🌐 Dịch** (vd "日本語版はまだありません（Englishで表示中）· 🌐 日本語に翻訳"). Bấm thì Claude Code dịch riêng bài / đề / bộ thẻ đó (chạy ngầm vài phút, **tốn hạn mức** của bạn) rồi trang tự tải lại. Bài nào cần mới dịch, không dịch hàng loạt.

| Nội dung | Bản dịch lưu ở (dữ liệu cá nhân, được sao lưu như phần còn lại) | Ghi chú |
|---|---|---|
| Bài học, trang chủ đề, Exam Guide, sổ bẫy | `notes/i18n/<chủ-đề>.<ja\|en\|vi>.md` | bài gốc sửa sau khi dịch → thanh báo bản dịch đã cũ, nút **Dịch lại** |
| Đề quiz / mock | `exams/<ngày>/i18n/<id-đề>.<lang>.md` | giữ số câu và chữ cái lựa chọn nên vẫn chấm như cũ; trang kết quả (giải thích) theo ngôn ngữ bài học |
| Lịch (tiêu đề buổi, mục agenda) | `plan/i18n/schedule.<lang>.json` | thanh 🌐 ở đầu bảng "Theo ngày học" trên trang khóa; một lần dịch cả lịch. Lệnh (`/hoc f …`) giữ nguyên. Replan thêm buổi mới → nút **Dịch phần còn thiếu** |
| Flashcard | `flashcards/i18n/flashcards.<lang>.md` | dịch theo từng thẻ; thêm thẻ mới thì thanh báo còn thẻ chưa dịch, bấm để dịch phần thiếu. Tiến độ ôn giữ nguyên khi đổi ngôn ngữ |

![Giao diện tiếng Nhật: bài học chưa có bản tiếng Nhật nên hiện bản English kèm nút 🌐 dịch](docs/images/07-ngon-ngu.png)

*Giao diện 日本語 (ô 🌐 góc phải). Bài học có bản gốc tiếng Việt và bản English, chưa có bản tiếng Nhật → hiện bản English và thanh 「🌐 日本語に翻訳」. Ảnh ở các mục khác chụp với giao diện Tiếng Việt.*

## 5. Sao lưu dữ liệu sang repo private

Dữ liệu học chỉ nằm trên máy bạn. Kết nối một repo private để sao lưu, dùng nhiều máy, và chạy nhắc LINE / Slack (mục 6).

### 5.1 Tạo repo dữ liệu private

Bằng GitHub CLI (đăng nhập một lần: `gh auth login`, rồi `gh auth setup-git` để git dùng chung đăng nhập):

```bash
gh repo create claude-code-cert-data --private --description "Dữ liệu học Claude Certified (cá nhân)"
```

Hoặc trên web: GitHub → **New repository** → tên `claude-code-cert-data` → chọn **Private** → Create. Nên để trống; nếu lỡ tick README / license / .gitignore thì vẫn dùng được (các file đó bị bỏ khỏi repo dữ liệu ở lần kết nối đầu).

> Repo này chứa hồ sơ, điểm và bài làm của bạn: **luôn để Private**.

### 5.2 Kết nối lần đầu

**Trên web:** cổng `index.html` → khung **☁ Sao lưu dữ liệu** (cuối trang) → dán URL repo → **🔗 Kiểm tra & kết nối**. Trang kiểm tra repo trước, hiện kết quả để bạn xác nhận, rồi mới kết nối. Sau đó khung hiện số file chưa sao lưu và hai nút **⬆ Sao lưu** / **🔄 Đồng bộ**.

![Khung hồ sơ và khung Sao lưu dữ liệu khi chưa kết nối repo private](docs/images/05-ho-so-sao-luu.png)

*Cuối cổng web: khung 👤 Hồ sơ người học (sửa hồ sơ, ngôn ngữ, quỹ thời gian) và khung ☁ Sao lưu dữ liệu — chưa kết nối thì hiện cảnh báo đỏ.*

**Bằng lệnh:**

```bash
python scripts/data_sync.py check https://github.com/<tài-khoản>/claude-code-cert-data.git   # chỉ kiểm tra, không đổi gì
python scripts/data_sync.py init  https://github.com/<tài-khoản>/claude-code-cert-data.git
```

Khi kết nối, repo được kiểm tra trước:

| Repo | Việc làm |
|---|---|
| Rỗng (hoặc chỉ có README / LICENSE / .gitignore do GitHub tạo) | Sao lưu toàn bộ dữ liệu trên máy lên |
| Có dữ liệu học hợp lệ (đã sao lưu từ máy khác bằng `data_sync.py`) | **Kéo về và đồng bộ**: file chỉ có trên repo → tải về; file có ở cả hai nơi mà khác nhau → **giữ bản trên máy**, trừ file mẫu trống do lần khởi tạo tạo ra (lấy bản trên repo); rồi đẩy phần của máy lên |
| Không phù hợp: có file không phải dữ liệu học (vd dán nhầm URL repo khung), `learner.json` hỏng, không có nhánh `main` | Dừng, báo lý do, **không thay đổi gì** trên máy |

Repo phải **tạo trước** trên GitHub và máy phải đăng nhập được (mục 5.1): nếu repo chưa có, sai URL, hoặc chưa đăng nhập, script **dừng và không commit gì** — dữ liệu vẫn nguyên trên máy, chỉ hiện cảnh báo. Khi chưa kết nối, đầu mỗi phiên Claude Code và khung ☁ trên web đều cảnh báo "chưa sao lưu".

Script tạo repo git riêng ở `.data-git/` (dùng chung thư mục làm việc, dữ liệu không phải dời đi đâu), commit và push. Sao lưu gồm: `learner.json`, `learner.md`, `courses/<id>/plan|progress|exams|reports|flashcards|notes|docs/`. **Không bao giờ** sao lưu `.line-secret.json`, `.slack-secret.json`, `notes/html/`, Excel, `.cache/`.

### 5.3 Dùng hằng ngày

```bash
python scripts/data_sync.py status     # file đã đổi, chưa sao lưu
python scripts/data_sync.py push       # sao lưu (/checkin và /tiendo replan tự chạy nếu đã có .data-git)
python scripts/data_sync.py pull       # đồng bộ hai chiều: kéo dữ liệu máy khác về, đẩy thay đổi của máy này lên
```

`push` và `pull` đều đồng bộ hai chiều: repo có commit mới từ máy khác thì merge trước. Cùng một file sửa ở cả hai nơi → **giữ bản trên máy đang chạy lệnh** (máy kia nhận bản này ở lần đồng bộ sau).

### 5.4 Máy mới / clone lại

**Trên web:** repo vừa clone, mở cổng `index.html` → khung **⬇ Bước 0 · Đã có dữ liệu học trên repo private?** → dán URL → **⬇ Khôi phục dữ liệu**. Repo được kiểm tra như mục 5.2; hợp lệ thì hồ sơ, lịch, điểm, bài học về máy và trang không hiện bước khởi tạo nữa. Bước 0 chỉ có ở repo mới clone (chưa có hồ sơ).

**Bằng lệnh:**

```bash
git clone https://github.com/ducnd1025g/claude-code-cert.git
cd claude-code-cert
python -m pip install -r requirements.txt
python scripts/learner.py init                                   # hoặc mở Claude Code một lần
python scripts/data_sync.py clone https://github.com/<tài-khoản>/claude-code-cert-data.git
python scripts/learner.py show                                   # kiểm tra hồ sơ, khóa, ngày thi đã về
```

`clone` và `init` là cùng một việc (mục 5.2). Máy đã có dữ liệu thì file khác repo vẫn **giữ bản trên máy**, không bị ghi đè. Học trên 2 máy: `pull` trước khi học, `push` sau khi học; lỡ quên thì lần đồng bộ sau tự merge, xung đột giữ bản trên máy đang chạy lệnh.

## 6. Nhắc học: Windows, LINE, Slack

Nội dung tin nhắn = nhiệm vụ hôm nay, nợ bài, mock kế tiếp của mọi khóa đang học (tạo bởi `scripts/status.ps1 -Line`). Xem trước trên máy:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\status.ps1 -Line
```

### 6.1 Thông báo Windows (không cần GitHub)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-reminder.ps1            # bật, giờ theo learner.json → reminder_time
powershell -ExecutionPolicy Bypass -File scripts\setup-reminder.ps1 -Remove    # tắt
```

Chỉ hiện khi còn khóa có lịch hôm nay mà chưa check-in. Đổi giờ: `/hoso thoigian` rồi chạy lại lệnh bật.

### 6.2 LINE

**a. Tạo kênh LINE nhận tin** (một lần):

1. Tạo **LINE Official Account** tại <https://entry.line.biz/> (gói miễn phí đủ cho 1 tin / ngày).
2. Trong LINE Official Account Manager → **Settings → Messaging API** → **Enable Messaging API**, chọn hoặc tạo Provider.
3. Mở <https://developers.line.biz/console/> → Provider → kênh vừa tạo:
   - tab **Messaging API** → **Channel access token (long-lived)** → **Issue** → chép token;
   - tab **Basic settings** → **Your user ID** (dạng `U` + 32 ký tự) → chép.
4. Tab **Messaging API** có mã QR: dùng app LINE quét để **kết bạn** với Official Account (không kết bạn thì không nhận được tin).

**b. Thử gửi từ máy**: tạo file `.line-secret.json` ở thư mục gốc repo (đã `.gitignore`, không bị sao lưu):

```json
{
  "channel_access_token": "<token dài ở bước a.3>",
  "user_id": "U0123456789abcdef0123456789abcdef"
}
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\send-line.ps1 -DryRun   # chỉ in nội dung
powershell -ExecutionPolicy Bypass -File scripts\send-line.ps1          # gửi thật
```

**c. Gửi tự động mỗi sáng (GitHub Actions trong repo dữ liệu)** — cần làm mục 5 trước:

```bash
python scripts/data_sync.py reminder line      # tạo .github/workflows/data-line-reminder.yml trỏ tới repo khung
python scripts/data_sync.py push               # đưa workflow lên repo dữ liệu

# đặt secret cho repo dữ liệu (dán giá trị khi được hỏi)
gh secret set LINE_CHANNEL_ACCESS_TOKEN --repo <tài-khoản>/claude-code-cert-data
gh secret set LINE_USER_ID --repo <tài-khoản>/claude-code-cert-data

# chạy thử ngay
gh workflow run data-line-reminder.yml --repo <tài-khoản>/claude-code-cert-data
gh run list --repo <tài-khoản>/claude-code-cert-data --limit 3
```

(Không dùng `gh`: repo dữ liệu → **Settings → Secrets and variables → Actions → New repository secret**; chạy thử ở tab **Actions** → workflow → **Run workflow**.)

### 6.3 Slack

**a. Tạo Incoming Webhook** (một lần):

1. Mở <https://api.slack.com/apps> → **Create New App** → **From scratch** → đặt tên (vd `Nhắc học`) → chọn workspace.
2. **Incoming Webhooks** → bật **Activate Incoming Webhooks** → **Add New Webhook to Workspace** → chọn kênh (hoặc DM chính mình) → **Allow**.
3. Chép **Webhook URL** dạng `https://hooks.slack.com/services/...` (giữ bí mật: ai có URL đều gửi được vào kênh).

**b. Thử gửi từ máy**: tạo `.slack-secret.json` ở thư mục gốc repo:

```json
{ "webhook_url": "https://hooks.slack.com/services/XXX/YYY/ZZZ" }
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\send-slack.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File scripts\send-slack.ps1
```

**c. Gửi tự động mỗi sáng**:

```bash
python scripts/data_sync.py reminder slack
python scripts/data_sync.py push
gh secret set SLACK_WEBHOOK_URL --repo <tài-khoản>/claude-code-cert-data
gh workflow run data-slack-reminder.yml --repo <tài-khoản>/claude-code-cert-data
```

### 6.4 Ghi chú về nhắc tự động

- **Giờ gửi**: cron trong workflow tính theo **UTC**. Mặc định `50 0 * * *` = 09:50 giờ Nhật (GitHub hay trễ vài phút nên gửi sớm 10 phút). Múi giờ khác: sửa dòng `cron` trong `.github/workflows/data-*-reminder.yml` rồi `data_sync.py push`. Ví dụ 10:00 giờ Việt Nam (UTC+7) ≈ `50 2 * * *`.
- **Dữ liệu mới nhất**: workflow đọc dữ liệu đã **push** lên repo dữ liệu. Check-in xong mà chưa push thì tin sáng hôm sau vẫn báo nợ.
- **Chi phí**: workflow chạy trên runner Windows của GitHub, mỗi lần khoảng 1 phút; nằm trong hạn mức phút miễn phí hằng tháng của repo private.
- Không có khóa nào đang học, hoặc đã qua ngày thi → workflow chạy nhưng không gửi gì.
- Repo dữ liệu nên để private. GitHub chỉ tự tắt workflow theo lịch sau 60 ngày không hoạt động với repo **public**; nếu lỡ để public thì `data_sync.py push` thường xuyên là đủ giữ workflow chạy.

## 7. Cập nhật bản mới

```bash
git pull
python -m pip install -r requirements.txt     # khi requirements.txt thay đổi
```

- Dữ liệu học không bao giờ bị `git pull` ghi đè.
- **Đừng sửa file có trong git** (`CLAUDE.md`, skill, script, `COURSE.md`...): lần pull sau sẽ conflict. Muốn Claude làm khác đi cho riêng bạn → ghi vào `learner.md` (`/hoso sua`).
- Đã lỡ sửa: `git stash` → `git pull` → `git stash pop` (hoặc `git checkout -- <file>` để bỏ sửa).

## 8. Làm lại từ đầu (reset dữ liệu)

Muốn đưa máy về đúng trạng thái **vừa clone, chưa khởi tạo** (xóa hồ sơ, lịch, điểm, đề, bài học, flashcard, note Skilljar...):

```bash
python scripts/learner.py reset                # chỉ liệt kê những gì sẽ xóa, không xóa gì
python scripts/learner.py reset --yes          # xóa thật
```

- Lệnh này **chỉ chạy bằng tay trong terminal** — không có nút trên web, và các job web chạy ngầm bị chặn gọi nó.
- Xóa mọi dữ liệu cá nhân trên máy: `learner.json`, `learner.md`, `courses/*/{plan,progress,exams,reports,flashcards,docs}/`, mọi file trong `courses/*/notes/` (trừ `release-updates.md` của repo khung), Excel, `courses/index.html`, `.data-git/` (liên kết sao lưu), token LINE / Slack, workflow `data-*.yml`, log job web, PDF trong `docs/`. **File có trong git không bị đụng.**
- Trước khi xóa, mọi thứ được nén vào `<tên-repo>-reset-<ngày-giờ>.zip` ở **thư mục cha của repo** (đổi bằng `--backup-dir <thư mục ngoài repo>`; bỏ bằng `--no-backup`). Khôi phục: giải nén file zip vào thư mục repo.
- Repo dữ liệu private trên GitHub **không bị xóa**. Lệnh báo trước nếu còn file chưa sao lưu lên đó. Muốn lấy lại sau này: Bước 0 trên web hoặc `python scripts/data_sync.py clone <url>`.
- Không gỡ tác vụ nhắc học trong Windows Task Scheduler (nếu đã cài ở mục 6.1).

Sau khi reset: mở lại Claude Code rồi `/hoso`, hoặc `python scripts/export_notes_html.py` và mở `courses/index.html` (hiện lại Bước 0 / Bước 1).

## 9. Gỡ lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Mở Claude Code không thấy trạng thái học | Chưa tin cậy thư mục, hoặc thiếu PowerShell: Windows dùng `powershell.exe` có sẵn; macOS / Linux cài `pwsh`. Chạy tay `python scripts/learner.py init` rồi `pwsh -File scripts/status.ps1` để xem lỗi |
| `pip install -r requirements.txt` lỗi `UnicodeDecodeError` / `cp932` | Đang dùng bản cũ của file; `git pull` lấy bản mới (file chỉ chứa ASCII) |
| Tiếng Việt trong PowerShell bị lỗi font / dấu `?` | Chỉ là hiển thị console; file vẫn đúng. Dùng Windows Terminal, hoặc chạy `chcp 65001` trước |
| Trang web báo "Chưa bật chế độ lưu" | Server cục bộ chưa chạy: mở một phiên Claude Code trong thư mục repo, hoặc `python scripts/notes_server.py --ensure` |
| Nút trên web báo "không tìm thấy lệnh claude" | Claude Code chưa nằm trong `PATH`: mở terminal mới sau khi cài, kiểm tra `claude --version` |
| `data_sync.py push` lỗi đăng nhập | `gh auth login` rồi `gh auth setup-git`; hoặc dùng Git Credential Manager đi kèm Git for Windows |
| Cảnh báo "không liên kết được repo dữ liệu" | Repo chưa tạo / sai URL / máy chưa đăng nhập GitHub (`gh auth login`, `gh auth setup-git`). Chưa có gì bị commit; sửa xong bấm ⬆ Sao lưu hoặc `data_sync.py push` |
| Kết nối báo "không phù hợp" | Dán nhầm URL (vd repo khung), hoặc repo chứa file khác dữ liệu học. Dùng repo private rỗng mới; `data_sync.py check <url>` để xem lý do |
| Sau đồng bộ, máy kia mất phần vừa sửa | Hai máy cùng sửa một file: bản của máy chạy đồng bộ sau thắng. Bản cũ vẫn còn trong lịch sử repo dữ liệu (`git --git-dir=.data-git log -p -- <file>`) |
| LINE không nhận tin | Chưa kết bạn với Official Account; token hết hạn / sai; `user_id` phải là "Your user ID" của bạn trong kênh, không phải LINE ID |
| Slack báo 403 / 404 | Webhook bị thu hồi hoặc app bị gỡ khỏi workspace: tạo webhook mới, cập nhật secret |
| Workflow nhắc chạy nhưng không gửi | Chưa push dữ liệu, chưa có khóa `active`, hoặc thiếu secret (log có dòng "bỏ qua") |
| `git pull` repo khung báo conflict | Bạn đã sửa file có trong git — xem mục 7 |

Vẫn gặp lỗi: mở Issue trên repo (đừng dán dữ liệu cá nhân, token hay webhook URL vào issue).
