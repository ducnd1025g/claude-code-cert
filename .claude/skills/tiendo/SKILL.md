---
name: tiendo
description: Báo cáo tiến độ ôn thi các khóa (CCDV-F, CCDV-P, ...) — so kế hoạch với thực tế, nợ bài, xu hướng điểm, mức sẵn sàng; hoặc lập kế hoạch bù khi bị chậm hay khi thêm / dời khóa (replan), có tính tổng thời gian của mọi khóa. Dùng khi người học hỏi "tôi đang ở đâu", "có kịp không", "bị chậm rồi", hoặc khi tổng kết cuối tuần.
argument-hint: "[khóa | all] [tuan | full | replan]"
---

# Báo cáo tiến độ

Tham số: $ARGUMENTS

1. Khóa: token là id/alias → khóa đó; `all` hoặc không nói → **mọi khóa đang active** (`learner.json` → `courses.<id>.status`), chạy lần lượt theo `order`. Chế độ = tham số còn lại (`tuan` | `full` | `replan`), mặc định `ngay`.
2. Gọi agent `ccd-coach` với `course` = `courses/<id>`, chế độ và ngày hôm nay (YYYY-MM-DD). Nhiều khóa → gọi lần lượt, mỗi khóa một lần.
3. Hiển thị tóm tắt coach trả về theo từng khóa, giữ nguyên trạng thái 🟢/🟡/🔴, các con số và hành động, kèm link file báo cáo. Nhiều khóa → thêm 1 dòng cuối về tổng tải học/ngày so với quỹ chung.
4. Chế độ `replan`:
   - Coach ghi `courses/<id>/plan/schedule.proposed.csv` và trả về bảng thay đổi (có tổng phút theo ngày của mọi khóa).
   - Trình bày bảng `| Ngày | Trước | Sau |` + rủi ro còn lại, rồi hỏi bằng AskUserQuestion: Áp dụng / Muốn chỉnh / Hủy (nhiều khóa → hỏi cho từng khóa trong cùng một lượt).
   - **Áp dụng** → sao lưu `courses/<id>/plan/schedule.csv` thành `courses/<id>/plan/schedule.backup-YYYYMMDD.csv`, thay bằng nội dung file proposed, xóa file proposed, chạy `scripts/status.ps1` để xác nhận, rồi chạy `python scripts/export_schedule_xlsx.py --course <id>` và `python scripts/export_notes_html.py --course <id>`. Sao lưu: có thư mục `.data-git/` thì chạy `python scripts/data_sync.py push -m "<việc vừa làm>"` (đưa dữ liệu cá nhân lên repo private riêng của người học, để nhắc LINE/Slack trong repo đó dùng dữ liệu mới). Script kiểm tra repo truy cập được TRƯỚC khi commit; không được thì không commit gì. Lỗi → **cảnh báo 1 dòng** (dữ liệu chỉ nằm trên máy, cách sửa trong thông báo), không chặn. Chưa có `.data-git/` → cảnh báo 1 dòng: chưa sao lưu, kết nối ở cổng web (khung ☁) hoặc `python scripts/data_sync.py init <url>`. Không bao giờ commit dữ liệu học vào repo khung.
   - **Muốn chỉnh** → nhận yêu cầu, gọi lại coach mode `replan` kèm yêu cầu đó.
   - **Hủy** → xóa file proposed.
   - Không bao giờ thay `plan/schedule.csv` của bất kỳ khóa nào khi chưa có xác nhận.
