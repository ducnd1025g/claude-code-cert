---
name: hoso
description: Hồ sơ người học — khởi tạo lần đầu khi mới clone repo (người học tự mô tả bản thân, quỹ thời gian, giờ nhắc, ngôn ngữ bài học / đề quiz / flashcard), xem hoặc sửa hồ sơ, đổi ngôn ngữ chung hoặc riêng từng khóa. Dùng khi status báo "CHƯA KHỞI TẠO HỒ SƠ NGƯỜI HỌC", khi người học muốn giới thiệu bản thân, đổi thời gian học, hoặc nói "đổi ngôn ngữ bài học / đề / flashcard sang ...".
argument-hint: "[ | xem | sua | ngonngu [khóa] [lesson=vi quiz=ja flashcard=vi] | thoigian]"
---

# Hồ sơ người học

Tham số: $ARGUMENTS

Dữ liệu cá nhân (không đưa lên git, xem `.gitignore`):
- `learner.md`: hồ sơ viết tự do, `CLAUDE.md` import vào mọi phiên → agent và skill đọc để cá nhân hóa ví dụ, độ sâu, lịch.
- `learner.json`: dữ liệu có cấu trúc cho script. Sửa **bằng** `python scripts/learner.py` (không sửa tay, trừ `learner.constraints`).

Ngôn ngữ (mã `vi` tiếng Việt · `ja` tiếng Nhật · `en` tiếng Anh):
- `lesson`: bài học (`notes/`), giải thích đề / kết quả chấm, note Skilljar mới.
- `quiz`: câu hỏi và lựa chọn của quiz / mock. Khác `en` → mock cuối và full trộn ~30% câu tiếng Anh vì đề thật có thể chỉ có tiếng Anh.
- `flashcard`: thẻ ôn (Q và A).
- Thuật ngữ kỹ thuật và code luôn giữ tiếng Anh. Câu trả lời trong chat và giao diện web vẫn theo ngôn ngữ chung của dự án.

## `/hoso` (chưa có `learner.md`) — khởi tạo lần đầu

Người học cũng có thể tự khởi tạo trên **cổng web** `courses/index.html` (khung "👋 Bước 1 · Khởi tạo hồ sơ" khi chưa có `learner.md`, sau đó là "👤 Hồ sơ người học"): các mục hồ sơ, ngôn ngữ, quỹ phút, giờ nhắc, múi giờ → `POST /api/learner` ghi thẳng `learner.md` + `learner.json` (không chạy Claude). Cấu trúc `learner.md` của web và của skill giống nhau (các mục `## Nền tảng`, `## Điểm mạnh / điểm yếu`, `## Lịch và ràng buộc`, `## Mục tiêu`, `## Ghi chú cho tutor / examiner`), nên sửa ở đâu cũng được. Người học chọn làm trên web → chỉ cần đưa địa chỉ: `python scripts/notes_server.py --url <khóa>`.

1. Chạy `python scripts/learner.py init` (tạo `learner.json` mặc định và file cá nhân trống của mọi khóa nếu thiếu).
2. Mời người học **tự mô tả** bằng lời (một tin nhắn, không cần theo mẫu). Gợi ý các ý: nghề nghiệp và số năm kinh nghiệm, công nghệ đang dùng; đã dùng Claude / Claude Code / Claude API tới đâu; điểm mạnh, điểm yếu; lịch làm việc, múi giờ, những ngày bận hoặc nghỉ sắp tới; chứng chỉ muốn thi, thứ tự, ngày thi dự kiến; mục tiêu (đậu lần đầu, điểm...). Gọi từ web (prompt có "Yêu cầu gửi từ trang web") thì không hỏi: chỉ chạy bước 1 và trả lời hướng dẫn chạy `/hoso` trong chat.
3. Sau khi người học mô tả, hỏi **một** lượt AskUserQuestion cho phần còn thiếu (đã nói thì không hỏi lại):
   - Ngôn ngữ bài học: Tiếng Việt / 日本語 / English
   - Ngôn ngữ đề quiz/mock: 日本語 / English / Tiếng Việt (gợi ý: ngôn ngữ sẽ chọn khi thi thật)
   - Ngôn ngữ flashcard: giống bài học / 日本語 / English / Tiếng Việt
   - Quỹ thời gian: 30/60 · 45/90 (mặc định) · 60/120 · 90/180 phút (ngày thường / cuối tuần)
4. Ghi:
   - `python scripts/learner.py lang --lesson <x> --quiz <y> --flashcard <z>`
   - `python scripts/learner.py budget --weekday <n> --weekend <m> --weekday-cap <≈n×1.7> --weekend-cap <≈m×1.5> [--reminder HH:MM] [--timezone <IANA>]`
   - Ngày bận / nghỉ người học nêu → thêm vào `learner.json` → `learner.constraints` (`{"from","to","max_minutes","reason"}`) bằng Edit.
   - `learner.md` theo mẫu dưới, viết ngắn gọn bằng lời của người học (không bịa thêm).
5. Khóa: nếu người học đã nói muốn học khóa nào và ngày thi → ghi `python scripts/learner.py course <id> --start-date <d> --exam-date <d> --tentative`, rồi đề nghị `/khoa batdau <id>` (lập lịch theo quỹ thời gian vừa chọn). Chưa nói → liệt kê khóa có sẵn (`/khoa ds`).
6. Chạy `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/status.ps1` và `python scripts/learner.py show`; trả lời ≤ 10 dòng: hồ sơ đã lưu, ngôn ngữ, quỹ thời gian, bước tiếp theo.

Mẫu `learner.md`:

```markdown
# Hồ sơ người học

## Nền tảng
- (nghề, số năm kinh nghiệm, công nghệ chính, nơi làm việc / múi giờ)
- (mức dùng Claude, Claude Code, Claude API, MCP, agent)

## Điểm mạnh / điểm yếu
- ...

## Lịch và ràng buộc
- (giờ học được trong ngày, ngày bận / nghỉ sắp tới — phần có ngày cụ thể cũng ghi vào learner.json → constraints)

## Mục tiêu
- (chứng chỉ, thứ tự, ngày thi dự kiến, mục tiêu điểm)

## Ghi chú cho tutor / examiner
- (cách giải thích ưa thích, ví dụ nên liên hệ: vd "so sánh với Salesforce Apex/Flow")
```

## `/hoso xem`

`python scripts/learner.py show` + tóm tắt `learner.md` (≤ 8 dòng). Không sửa file.

## `/hoso sua`

Hỏi người học muốn đổi gì (hoặc lấy từ lời người học), sửa đúng mục đó trong `learner.md`; thay đổi về quỹ phút / giờ nhắc / ngôn ngữ thì ghi qua `scripts/learner.py`. Quỹ phút đổi mà có khóa active → đề nghị `/tiendo all replan`.

## `/hoso ngonngu [khóa] [lesson=.. quiz=.. flashcard=..]`

- Không có giá trị → hỏi bằng AskUserQuestion (3 câu như bước 3).
- Không nêu khóa → đổi ngôn ngữ chung: `python scripts/learner.py lang --lesson .. --quiz .. --flashcard ..`.
- Nêu khóa → chỉ khóa đó: `python scripts/learner.py lang --course <id> ...`; bỏ thiết lập riêng: `--course <id> --reset`.
- Nhắc: bài học, flashcard và đề **đã tạo** giữ nguyên ngôn ngữ cũ; chỉ bài / thẻ / đề mới theo ngôn ngữ mới. Muốn soạn lại một bài: `/hoc <khóa> <chủ đề> mới`.

## `/hoso thoigian`

Hỏi quỹ phút, trần, giờ nhắc, múi giờ, ngày bận → `python scripts/learner.py budget ...` (+ `constraints`). Có khóa active → đề nghị `/tiendo all replan`; giờ nhắc đổi → chạy lại `scripts/setup-reminder.ps1` nếu người học đã bật nhắc Windows.

## Quy tắc

- Không đưa `learner.md`, `learner.json` lên git; không chép nội dung hồ sơ vào file có trong git (`CLAUDE.md`, `README.md`, `COURSE.md`, agent, skill).
- Ghi đúng lời người học, không suy diễn thêm điểm yếu hay mục tiêu.
