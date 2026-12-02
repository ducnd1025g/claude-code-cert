---
name: lich
description: Xem danh sách việc học của một ngày trong kế hoạch các khóa (CCDV-F, CCDV-P, ...; mặc định hôm nay, chọn được ngày khác) — checklist nhiệm vụ, số phút, số câu và mục tiêu, trạng thái check-in, điểm của ngày đó. Dùng khi người học hỏi "hôm nay / mai / thứ 7 học gì", "lịch ngày 5/11", "hôm qua phải làm gì".
argument-hint: "[khóa] [mai | hôm qua | nợ | T2…CN | dd/MM | yyyy-MM-dd | +N | -N]"
---

# Danh sách học theo ngày

Tham số: $ARGUMENTS

0. Token đầu là id/alias của một khóa (`courses.json`, `course.json` → `aliases`) → chỉ xem khóa đó (`-Course <id>`), bỏ token khỏi tham số. Không có → xem **mọi khóa** có lịch ngày đó.
1. Đổi tham số thành ngày `yyyy-MM-dd` (hôm nay = ngày hiện tại theo `learner.timezone`; năm mặc định là năm của kế hoạch):
   - trống / `hôm nay` → hôm nay · `mai` → +1 · `mốt` / `ngày kia` → +2 · `hôm qua` → −1 · `+N` / `-N` → cộng/trừ N ngày
   - `T2`…`T7`, `CN` (hoặc `thứ 2`…`chủ nhật`) → ngày gần nhất tính từ hôm nay trở đi (hôm nay đúng thứ đó → hôm nay)
   - `dd/MM` hoặc `d/M` → ngày/tháng kiểu Việt (`5/11` = ngày 5 tháng 11) · `MM-dd` hoặc `yyyy-MM-dd` → kiểu ISO (`11-05` = ngày 5 tháng 11)
   - `nợ` / `ngày bị nợ` → mọi ngày trong dòng `NỢ BÀI` (và `LÀM DỞ` nếu có) của `scripts/status.ps1`, theo từng khóa (dạng `MM-dd`, năm theo kế hoạch); không có nợ → báo 1 dòng và dừng
   - Không rõ là ngày nào → hỏi lại 1 câu, không đoán.
2. Chạy `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/day.ps1 -Date <yyyy-MM-dd> [-Course <id>]` (nhiều ngày → chạy lần lượt từng ngày, cũ trước).
3. Trình bày nguyên văn kết quả (đã là markdown, mỗi khóa một khối có nhãn `[CCDV-F]`, `[CCDV-P]`). Không giảng bài, không đọc note. Chỉ thêm tối đa 1 dòng khi cần:
   - Tổng phút các khóa trong ngày vượt quỹ (`learner.json` → `learner`) → nhắc `/tiendo replan`.
   - Xem ngày khác hôm nay mà muốn học luôn bài đó → nhắc lệnh `/hoc <id> <chủ đề> phần N` như trong danh sách.
   - Không đổi `plan/schedule.csv` ở đây — muốn dời lịch thì dùng `/tiendo <id> replan`.
