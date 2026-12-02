---
name: checkin
description: Check-in học hằng ngày cho một khóa (CCDV-F, CCDV-P, ...) — xem nhiệm vụ hôm nay, ghi kết quả buổi học vào courses/<khóa>/progress/log.csv, báo nợ bài và nhắc lịch ngày mai. Dùng khi người học nói đã học xong, muốn ghi nhận buổi học, báo bỏ buổi, hoặc hỏi "hôm nay học gì".
argument-hint: "[khóa] [YYYY-MM-DD] [done|partial|skip] [số phút] [ghi chú]"
---

# Check-in học tập

Tham số: $ARGUMENTS

0. Chọn khóa theo mục "Chọn khóa" trong `CLAUDE.md`. Hôm nay có nhiều khóa có lịch mà người học không nói rõ → hỏi khóa nào trong cùng lượt AskUserQuestion ở bước 3 (cho phép chọn nhiều: check-in lần lượt từng khóa). Gọi `<khóa>` là thư mục `courses/<id>/`.
1. Chạy `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/status.ps1` để lấy trạng thái mọi khóa.
2. Ngày check-in = ngày trong tham số nếu có, mặc định hôm nay. Đọc dòng của ngày đó trong `<khóa>/plan/schedule.csv`.
   - Người học chỉ hỏi "hôm nay học gì" → trình bày nhiệm vụ hôm nay của mọi khóa (như `/lich`) và dừng ở đây.
3. Thu thập thông tin từ tham số; phần còn thiếu hỏi bằng **một** lần AskUserQuestion:
   - Trạng thái: Hoàn thành (`done`) / Một phần (`partial`) / Bỏ buổi (`skipped`)
   - Thời gian học: ~30 / ~60 / ~90 / ≥120 phút (bỏ qua nếu `skipped`)
   - Mức hiểu chủ đề: 4 Tự tin / 3 Tạm ổn / 2 Còn mơ hồ / 1 Chưa hiểu
   - Ghi chú (không bắt buộc; lấy từ ô "Other" hoặc lời người học)
4. Ghi vào `<khóa>/progress/log.csv` theo cột `date,status,minutes,completed_tasks,confidence,notes`:
   - `completed_tasks`: tóm tắt ngắn các task đã làm (đối chiếu kế hoạch và lời người học), nối bằng `;`, bọc trong `"`
   - `notes`: bọc trong `"`, đổi mọi `"` bên trong thành `'`
   - Đã có dòng cùng ngày → sửa dòng đó, không tạo dòng trùng
5. Chạy `python scripts/export_schedule_xlsx.py --course <id>` để cập nhật file Excel của khóa. Nếu báo file đang mở trong Excel → nhắc người học đóng file rồi chạy lại; không coi là lỗi check-in. Chạy tiếp `python scripts/export_notes_html.py --course <id>` để mục lục `<khóa>/notes/html/index.html` cập nhật trạng thái và điểm.
6. Sao lưu: có thư mục `.data-git/` thì chạy `python scripts/data_sync.py push -m "<việc vừa làm>"` (đưa dữ liệu cá nhân lên repo private riêng của người học, để nhắc LINE/Slack trong repo đó dùng dữ liệu mới). Script kiểm tra repo truy cập được TRƯỚC khi commit; không được thì không commit gì. Lỗi → **cảnh báo 1 dòng** (dữ liệu chỉ nằm trên máy, cách sửa trong thông báo), không chặn. Chưa có `.data-git/` → cảnh báo 1 dòng: chưa sao lưu, kết nối ở cổng web (khung ☁) hoặc `python scripts/data_sync.py init <url>`. Không bao giờ commit dữ liệu học vào repo khung.
7. Chạy lại `scripts/status.ps1` và trả lời **ngắn, ≤ 10 dòng**:
   - ✅ Đã ghi <khóa> · streak hiện tại
   - Ngày quiz/mock mà `<khóa>/progress/scores.csv` chưa có điểm ngày đó → nhắc lệnh cần chạy (`/quiz <id> ...`, `/mock <id> N`)
   - Nợ bài: 1–2 buổi → đề xuất ngày cuối tuần gần nhất để bù; ≥ 3 buổi → đề nghị `/tiendo <id> replan`
   - Mức hiểu ≤ 2 → đề xuất `/quiz <id> <chủ đề> 10` hoặc `/hoc <id> <chủ đề>` (phần còn mơ hồ)
   - Khóa khác hôm nay còn chưa check-in → nhắc 1 dòng
   - Kế hoạch ngày mai của mọi khóa: tiêu đề + số phút

Không giảng bài trong lúc check-in.
