---
name: mock
description: Thi thử cho một khóa (CCDV-F, CCDV-P, ...) — mock exam 20 câu (40 phút) độ khó tăng dần (1–6) hoặc full mock theo format đề thật; chấm điểm, thống kê chủ đề xuất hiện, ước lượng mức sẵn sàng và đề xuất chủ đề cần ôn tiếp. Dùng khi người học muốn thi thử hoặc đến ngày mock trong kế hoạch.
argument-hint: "[khóa] [1-6 | full]"
---

# Mock exam

Tham số: $ARGUMENTS

0. Chọn khóa theo mục "Chọn khóa" trong `CLAUDE.md`; với `/mock` không có tham số, ưu tiên khóa có buổi mock hôm nay. Gọi `<khóa>` là thư mục `courses/<id>/`. Mọi đường dẫn dưới đây nằm trong `<khóa>`. Ngôn ngữ: `python scripts/learner.py show --json` → `courses[].languages` của khóa (`lesson`, `quiz`, `flashcard`); truyền cho agent dưới tên `languages`.
1. Xác định đề:
   - `1`–`6` → id `mock-N`, 20 câu, difficulty N, 40 phút
   - `full` → id `full-K` (K = số file `<khóa>/exams/*/full-*.md` hiện có, không tính `.key`/`.result`, + 1), số câu và thời gian theo `COURSE.md` (mặc định 60 câu, 105 phút), difficulty 3–6
   - trống → mock kế tiếp trong `<khóa>/plan/schedule.csv` chưa có điểm trong `<khóa>/progress/scores.csv`
2. Đề đã tồn tại (Glob `<khóa>/exams/*/<id>.md`) — giữ nguyên thư mục ngày của đề đó:
   - Đã có `<id>.result.md` → hỏi bằng AskUserQuestion: làm lại đúng đề này (`retake`, không tính vào thống kê chủ đề) hay tạo biến thể mới (`<id>-b`)?
   - Chưa có result → hiển thị lại đề cũ, không tạo mới.
3. Chưa có đề → gọi agent `ccd-examiner` (`course` = `<khóa>`, `languages`, mode `mock` hoặc `full`, date `YYYYMMDD` hôm nay → thư mục `<khóa>/exams/<YYYYMMDD>/`), rồi **kiểm tra lặp ≤ 30%** như `/quiz` bước 2.2 (biến thể `<id>-b` cũng kiểm tra; retake đúng đề cũ thì không).
4. Xuất `<id>.docx` và HTML, đưa link trang làm bài như `/quiz` bước 2.3–2.4. Mặc định làm trên web (đồng hồ, đánh dấu đoán, Nộp bài → chấm và lưu ngay; làm lại đề đã chấm: nút "Làm lại (retake)" trên trang). Người học muốn làm trong chat → hỏi bằng AskUserQuestion như `/quiz` bước 2.4 (cùng quy tắc: không đọc `*.key.md`, không gợi ý, code đúng format). Nhắc: bấm giờ, làm liền một mạch, đánh dấu câu phân vân.
5. Khi người học nộp bài:
   - **Trên web** (báo "đã nộp") → không gọi grader; đọc `<khóa>/exams/*/<id>.result*.md` mới nhất.
   - **Trong chat** → gọi `ccd-grader` (`course` = `<khóa>`, `languages`), rồi chạy `python scripts/export_exam_docx.py --course <id-khóa> <id>` để có `<id>.result.docx`.

   Trình bày:
   - Điểm vs target trong kế hoạch → ĐẠT / CHƯA ĐẠT
   - Thống kê chủ đề xuất hiện (bảng section / chủ đề / số câu / % đúng)
   - Ước lượng mức sẵn sàng thi (kèm sai số)
   - Chủ đề cần ôn tiếp + lệnh cụ thể
   - Giải thích cả câu sai lẫn câu đúng (đọc `<khóa>/exams/*/<id>.result.md`): câu sai → đáp án đúng · lý do · vì sao lựa chọn đã chọn sai; câu đúng → vì sao đúng · vì sao các lựa chọn khác sai (gọn hơn); câu đoán trúng (`?`) cũng cần xem lại
6. Gọi agent `ccd-coach` chế độ `tuan` (`course` = `<khóa>`, truyền ngày hôm nay) và hiển thị 3 hành động cho tuần tới. Hôm nay chưa check-in → nhắc `/checkin <id-khóa>`.
