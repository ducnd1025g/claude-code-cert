---
name: hoc
description: Học chủ đề của một khóa (CCDV-F, CCDV-P, ...) theo kế hoạch hôm nay hoặc chủ đề chỉ định — tạo/mở bài học trong courses/<khóa>/notes/ (giải thích, kiến thức trọng tâm, bẫy đề thi, ví dụ thực tế) kèm flashcard; hoặc ôn flashcard. Dùng khi người học muốn bắt đầu buổi học, xem lý thuyết một chủ đề, hoặc ôn flashcard.
argument-hint: "[khóa] [chủ đề] | [khóa] flashcards [nhóm] | [khóa] flashcards pack"
---

# Học theo kế hoạch

Tham số: $ARGUMENTS

Bước 0: chọn khóa theo mục "Chọn khóa" trong `CLAUDE.md` (token đầu là id/alias thì bỏ token đó khỏi tham số). Gọi `<khóa>` là thư mục `courses/<id>/`. Đọc `<khóa>/COURSE.md` nếu chưa đọc trong phiên. Ngôn ngữ: `python scripts/learner.py show --json` → `courses[].languages` của khóa (`lesson`, `quiz`, `flashcard`); truyền cho agent dưới tên `languages`.

## `/hoc` hoặc `/hoc [khóa] <chủ đề>`

1. Tham số trống → lấy `topic`, `title`, `tasks` của hôm nay trong `<khóa>/plan/schedule.csv`. Ngày mock/quiz/review → nói rõ hôm nay không học bài mới và chỉ ra lệnh cần chạy (`/mock <id> N`, `/quiz <id> ...`).
2. Ánh xạ tên chủ đề về chủ đề chuẩn (`<khóa>/course.json` → `topics`, bảng trong `COURSE.md`). Grep tiêu đề trong file note tương ứng (`<khóa>/notes/`) xem phần này đã có chưa.
   - Đã có → đọc và trình bày lại; chỉ tạo lại khi người học yêu cầu "mới" / "chi tiết hơn".
   - Chưa có → gọi agent `ccd-tutor` (mode `note`) với: `course` = `<khóa>`, chủ đề chuẩn, phạm vi (`title`, vd "phần 2"), `tasks` của ngày, `languages`, mức hiểu gần nhất của chủ đề (`<khóa>/progress/log.csv`) và % đúng (`<khóa>/progress/topic-stats.csv`).
3. Chạy `python scripts/export_notes_html.py --course <id>` để có bản HTML (`<khóa>/notes/html/<yyyymmdd>/<slug>.html` theo ngày học, mục lục `<khóa>/notes/html/index.html`).
4. Trình bày trong chat (trích từ note giữ nguyên ngôn ngữ bài học): 5 ý trọng tâm + 3 bẫy nguy hiểm nhất + link tới file note và trang HTML của ngày học. Không dán toàn bộ note.
5. Kết thúc bằng bước tiếp theo theo kế hoạch hôm nay, vd: "Đọc note 30 phút → `/quiz <id> Reliability Engineering 10` → `/checkin <id>`".

## `/hoc [khóa] flashcards [nhóm]`

Mở đầu bằng 1 dòng: có bản ôn trên trình duyệt `<khóa>/notes/html/flashcards.html#g=<nhóm>` (lật thẻ, tự chấm, lưu tiến độ; chạy `python scripts/export_notes_html.py --course <id>` trước để có thẻ mới nhất). Người học chọn ôn trong chat thì:
1. Đọc `<khóa>/flashcards/flashcards.md`. Chọn 15 thẻ: có nhóm chỉ định thì chỉ lấy nhóm đó; không thì ưu tiên chủ đề % đúng thấp trong `<khóa>/progress/topic-stats.csv` và chủ đề vừa học.
2. Mỗi lượt hiện 5 câu `Q` (ẩn `A`; thẻ đã viết bằng ngôn ngữ `flashcard`, hiện nguyên văn), chờ người học trả lời, rồi hiện `A` và đánh dấu đúng/sai.
3. Cuối buổi: tỷ lệ nhớ + danh sách thẻ sai để ôn lại. Không ghi file.

## `/hoc [khóa] flashcards pack`

Gọi `ccd-tutor` mode `pack` với `course` = `<khóa>` và `languages` để đảm bảo ≥ 120 thẻ, mỗi nhóm ≥ 6 thẻ. Báo số thẻ theo nhóm.
