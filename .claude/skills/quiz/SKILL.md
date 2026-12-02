---
name: quiz
description: Tạo và chấm quiz luyện tập cho một khóa (CCDV-F, CCDV-P, ...) theo phong cách Claude Certification — theo chủ đề hôm nay, chủ đề chỉ định, chủ đề yếu (weak), diagnostic, hoặc làm lại câu sai (retry). Dùng khi người học muốn làm câu hỏi luyện tập hoặc nộp đáp án quiz.
argument-hint: "[khóa] [today | <chủ đề> + <chủ đề> | weak | diagnostic | retry <id...>] [số câu]"
---

# Quiz luyện tập

Tham số: $ARGUMENTS

## Bước 0 — Chọn khóa

Theo mục "Chọn khóa" trong `CLAUDE.md` (token đầu là id/alias → bỏ khỏi tham số). Gọi `<khóa>` là thư mục `courses/<id>/`. Chủ đề chỉ định nằm trong `topics` của khóa khác → hỏi lại khóa, không đoán. Ngôn ngữ: `python scripts/learner.py show --json` → `courses[].languages` của khóa (`lesson`, `quiz`, `flashcard`); truyền cho agent dưới tên `languages`.

## Bước 1 — Xác định đề

- **Số câu**: số ở cuối tham số; mặc định = cột `questions` của hôm nay trong `<khóa>/plan/schedule.csv`, nếu 0 thì 10.
- **Chế độ**:
  - trống hoặc `today` → `quiz` với `topic` hôm nay; nếu topic là `Tổng hợp` → `weak`
  - `weak` → `weak` · `diagnostic` → `diagnostic` (mặc định 20 câu) · `retry <id...>` → `retry`
  - còn lại → `quiz`; tách chủ đề bằng `+` và ánh xạ về chủ đề chuẩn (`<khóa>/course.json` → `topics`)
- **Độ khó** = số đề mock đã chấm trong `<khóa>/progress/scores.csv` + 1 (tối đa 6); `weak`/`retry` +1 (tối đa 6); `diagnostic` = 3.
- **id**: `quiz-YYYYMMDD-<slug-chủ-đề>` · `weak-YYYYMMDD` · `retry-YYYYMMDD` · `diagnostic-YYYYMMDD`; thêm `-2`, `-3` nếu đã tồn tại (Glob `<khóa>/exams/*/<id>.md`).
- **Thư mục**: `<khóa>/exams/<YYYYMMDD hôm nay>/` — mọi file của đề nằm ở đây.

## Bước 2 — Ra đề

1. Gọi agent `ccd-examiner` với `course` = `<khóa>`, id, mode, topics, count, difficulty, `languages`, date `YYYYMMDD` (và source_ids nếu `retry`).
2. **Kiểm tra lặp**: `python scripts/exam_web.py overlap --course <id-khóa> <id>`. Exit 1 (lặp > 30%, không tính câu đang sai) → SendMessage cho examiner vừa chạy: thay đúng các câu được liệt kê; chạy lại kiểm tra (tối đa 2 vòng, vẫn vượt thì báo người học).
3. Chạy `python scripts/export_exam_docx.py --course <id-khóa> <id>` (bản `.docx`) và `python scripts/export_notes_html.py --course <id-khóa>` (trang làm bài).
4. Lấy địa chỉ: `python scripts/notes_server.py --url <id-khóa>` (tự bật server nếu chưa chạy) → trang làm bài là `<gốc>/notes/html/exams/<id>.html` cùng thư mục với các link in ra. Báo số câu, thời gian gợi ý, link, nhắc không tra cứu. Mặc định **làm trên web**: Nộp bài là chấm và lưu ngay (result.md, scores.csv, topic-stats.csv, docx, HTML).
   - Người học muốn làm trong chat → Read `<id>.md` và hỏi **toàn bộ** câu bằng AskUserQuestion theo mục "Quiz / mock" trong `CLAUDE.md` (4 câu/lượt, code đúng format, lượt cuối hỏi câu đoán + thời gian), ghép đáp án `1A 2C 3BD 7B? ...` rồi sang bước 3.

⚠️ Không Read/Grep `courses/*/exams/*/*.key.md` trong luồng chính — chỉ `ccd-grader` và bộ chấm web (`scripts/exam_web.py`, chạy sau khi nộp) được đọc. Không tự giải hay gợi ý đáp án trước khi người học nộp bài.

## Bước 2b — Khi người học báo đã nộp trên web ("đã nộp", "xong")

Không gọi grader (đã chấm). Glob `<khóa>/exams/*/<id>.result*.md`, đọc bản mới nhất rồi làm tiếp bước 3.4–3.6.

## Bước 3 — Chấm (khi người học gửi đáp án)

1. Gọi agent `ccd-grader` với `course` = `<khóa>`, id, answers (nguyên văn), `languages`, date hôm nay, time_used (nếu người học nói).
2. Grader báo đáp án mơ hồ → hỏi lại đúng những câu đó rồi gọi lại grader.
3. Chạy `python scripts/export_exam_docx.py --course <id-khóa> <id>` để có bản `<id>.result.docx` trong thư mục của đề.
4. Hiển thị tóm tắt của grader. Đọc `<khóa>/exams/<YYYYMMDD>/<id>.result.md` (lúc này được phép) và giải thích (bằng ngôn ngữ `lesson`) **cả câu sai lẫn câu đúng**: câu sai → đáp án đúng · lý do chính · vì sao đáp án đã chọn sai; câu đúng → vì sao đúng · vì sao các lựa chọn còn lại sai (gọn hơn). Code hiển thị theo format code.
5. Điểm < target của hôm nay → đề xuất `/hoc <id-khóa> <chủ đề yếu>`. Hôm nay chưa có dòng trong `<khóa>/progress/log.csv` → nhắc `/checkin <id-khóa>`.
6. Câu sai do bẫy → đề nghị thêm 1 dòng vào `<khóa>/notes/traps.md`.
