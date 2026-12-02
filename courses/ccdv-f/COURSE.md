# Khóa CCDV-F · Claude Certified Developer – Foundations

Quy tắc riêng của khóa này. Quy tắc chung (người học, lệnh, cách hiển thị đề, cấu trúc dữ liệu) nằm ở `CLAUDE.md` gốc. Mọi đường dẫn dưới đây tính từ thư mục khóa `courses/ccdv-f/`.

- Exam Guide chính thức **v1.1, hiệu lực từ 2026-12-07** (xác minh 2026-11-30): `exam-guide.md`, PDF gốc trên Skilljar: <https://anthropic-partners.skilljar.com/page/partner-certifications> (`course.json` → `exam_guide_url`). Đây là nguồn sự thật về phạm vi đề, trọng số và mục tiêu. Bản v1.0 / bản 11/2026 (53 câu, trọng số khác) **không dùng**.
- Ngày bắt đầu, ngày thi (tạm đặt hay đã chốt) là dữ liệu cá nhân: `learner.json` → `courses.ccdv-f`. Đăng ký Pearson xong thì chốt bằng `/khoa ngaythi f <ngày>`.
- Khóa này nên học **trước** CCDV-P và là nền cho CCDV-P.
- Mục tiêu: đậu lần đầu, mock ≥ 80%.

## Thông tin đề thi

- 70 câu (60 tính điểm, 10 không tính), 120 phút, phí 125 USD.
- Câu hỏi dạng tình huống, chọn 1 hoặc chọn nhiều (mỗi câu ghi số đáp án cần chọn).
- Đậu ở scaled 720/1000; dự án quy đổi gần đúng thành 72% để so điểm luyện tập.
- Khác CCDV-P: đề kiểm tra **xây dựng và tích hợp đúng** (đọc/viết request Messages API, chẩn đoán lỗi tích hợp từ trace và error output, đặt cache breakpoint, sửa tool description, chọn cơ chế Skill/MCP/tool), chưa phải vận hành ở quy mô fleet.

## Domain và chủ đề chuẩn

| Mã | Domain | Trọng số | Chủ đề |
|---|---|---|---|
| **AGENT** | Agents and Workflows | 17% | Architecture & Runtime Selection · Agent SDK & Hooks · Agent Pattern Diagnosis |
| **APP** | Applications and Integration | 20% | Messages API Mechanics · Application Boundary & Surfaces · Configuration & SDLC Integration · Integration Resilience |
| **CC** | Claude Code | 8% | Claude Code Operation · Claude Code Customization & Extension |
| **EVAL** | Eval, Testing, and Debugging | 10% | Evaluation Design · Failure-Mode Diagnosis |
| **MODEL** | Model Selection and Optimization | 12% | Generation Mechanics & Model Options · Model Tier Selection & Release Planning · Cost Diagnosis & Optimization |
| **PROMPT** | Prompt and Context Engineering | 15% | Context Management for Long Sessions · Prompt Revision · Structured Output & Defensive Parsing · Grounding & Source Citation |
| **SEC** | Security and Safety | 8% | Prompt Injection & Jailbreak Defense · Deterministic Guardrails & Least Privilege · API Key & Credential Handling |
| **TOOL** | Tools and MCP | 10% | Tool Design & Response Shaping · MCP Server Development · Capability Mechanism Selection |

Tên skill đầy đủ trong guide hơi khác tên chủ đề rút gọn (vd "Context Management for Long-Running Sessions" → `Context Management for Long Sessions`). `Tổng hợp` trong schedule là ngày ôn trộn; quiz ngày đó mặc định chuyển sang `weak`.

**Ngoài phạm vi**: huấn luyện / fine-tune model; giá và hạn mức cụ thể của một gói thương mại để học thuộc; chi tiết UI Console / claude.ai; quản trị tổ chức thuần túy (billing, mời thành viên).

## Ghi chú cho `ccd-tutor`

- Kinh nghiệm riêng của người học: `learner.md`. Mặc định coi người học dùng Claude Code nhiều hơn gọi Messages API trực tiếp, nên phần **APP** (Messages API, streaming event, stop reason, phân loại lỗi) và **MODEL** (cache breakpoint, batch, effort) cần ví dụ **request/response JSON và code Python/TypeScript chạy được**.
- Mục "Kiến thức trọng tâm" chỉ ra skill nào trong `exam-guide.md` mục 5 mà nó phục vụ. Bám 3 câu mẫu mục 7: chúng cho thấy đề hỏi chi tiết cơ chế (`message_stop` là terminal event, breakpoint theo nhịp thay đổi, sửa tool description thay vì system prompt).
- Mỗi note có bài **lab nhỏ** khi lịch ghi "lab" (Python SDK `anthropic` hoặc TypeScript SDK), vì guide khuyến nghị "build and ship at least one tool-using agent".
- Tính năng beta / mới hơn guide (12/2026): ghi "(beta)" hoặc "(mới — chưa chắc có trong đề)", thêm vào `notes/release-updates.md`, không dùng làm đáp án đúng trong phần bẫy.
- Note nào cũng là nền cho CCDV-P: cuối note thêm 1 dòng "→ CCDV-P: <chủ đề Professional liên quan>".

## Quy tắc ra đề (`ccd-examiner`)

- Đọc `exam-guide.md` mục 5 và 7 trước khi ra mock/full/diagnostic; mỗi câu gắn được với một skill trong mục 5.
- **Mô phỏng câu mẫu mục 7**: một đoạn code, trace, request JSON, config hoặc usage data có lỗi cụ thể; câu hỏi "thay đổi nào sửa trực tiếp nhất / giảm cost nhiều nhất mà không đổi hành vi / sửa đáng tin nhất".
- Distractor dựa trên hiểu lầm có thật: tăng `max_tokens` để chữa truncation thay vì đọc stop reason; coi `content_block_stop` là kết thúc message; retry mọi lỗi như nhau (kể cả 400 invalid request); tăng TTL cache khi breakpoint đặt sai; đổi model nhỏ hơn để giảm cost khi vấn đề là cache; thêm câu vào system prompt thay vì sửa tool description/schema; ép `tool_choice`; thêm tool trùng chức năng; dùng prompt làm ranh giới bảo mật thay vì hook/permission deterministic; nhúng API key vào client; dùng admin key cho ứng dụng; nhồi toàn bộ tài liệu vào context khi corpus lớn và đổi liên tục; parse JSON từ text tự do không validate.
- **Phân bổ câu** theo trọng số 17/20/8/10/12/15/8/10 (largest remainder):
  - 20 câu: AGENT 3 · APP 4 · CC 2 · EVAL 2 · MODEL 2 · PROMPT 3 · SEC 2 · TOOL 2.
  - 60 câu: AGENT 10 · APP 12 · CC 5 · EVAL 6 · MODEL 7 · PROMPT 9 · SEC 5 · TOOL 6.
  - `diagnostic` 20 câu: như đề 20 câu, độ khó 3.
- **Thang độ khó** (ví dụ): 1 nhận ra cơ chế (429 thì backoff, 400 thì sửa request) · 3 đọc đoạn code streaming 10 dòng tìm lỗi terminal event · 5 nhiều ràng buộc (giảm cost không đổi hành vi, không tăng latency) · 6 trace agent nhiều bước có cả lỗi tích hợp lẫn lỗi prompt.
- **Ngôn ngữ**: theo `languages.quiz` của người học (`learner.json`). Khác `en` → mock 3–4 và full: khoảng 30% câu tiếng Anh theo văn phong mục 7 Exam Guide (đề thật có thể chỉ có tiếng Anh). `en` → toàn bộ tiếng Anh.

## Lịch và mock

- Mock 20 câu (40 phút) `mock-1` … `mock-4` (độ khó 1–4); full mock 60 câu (105 phút) `full-1` khoảng 1 tuần trước ngày thi.
- Target: mock-1 55% · mock-2 62% · mock-3 68% · mock-4 72% · full-1 75%.
- Ngưỡng sẵn sàng (`pass_score_pct` = 72): < 65% chưa sẵn sàng · 65–71% sát ngưỡng · 72–81% khá · ≥ 82% sẵn sàng.
- Trước ngày thi 2 tuần: đăng ký Pearson (chốt `exam_date`), tải lại Exam Guide kiểm tra version mới, kiểm tra ngôn ngữ đề.

<!-- skilljar:start -->

## Tài liệu Skilljar (prep course)

> Sinh tự động từ `.claude/skills/skilljar/paths.json` bằng `python scripts/skilljar_index.py`, đừng sửa tay. Trạng thái đã đọc và link note xem ở trang web của khóa (`notes/html/skilljar.html`). Tên EN ghi "(suy ra)" là đặt theo slug URL, chưa đối chiếu tiêu đề chính thức.

**Path `f`:** [CCDV-F prep course (日本語)](https://anthropic-partners.skilljar.com/path/claude-certified-developer-foundations-prep-course-japanese)

| # | Tên tiếng Anh | Tên tiếng Nhật | Link | Quy mô |
|---|---|---|---|---|
| 1 | MSO Foundations | MSO Foundations | [JA](https://anthropic-partners.skilljar.com/mso-foundations-japanese) |  |
| 2 | Production-Grade Prompting, Agents & Tool Use | 本番品質のプロンプティング、エージェント、ツールユース | [JA](https://anthropic-partners.skilljar.com/production-grade-prompting-agents-tool-use-japanese) | 28 màn |
| 3 | Claude Code, MCP & Integrations | Claude Code、MCP & インテグレーション | [JA](https://anthropic-partners.skilljar.com/claude-code-mcp-integration-japanese) | 22 màn |
| 4 | Production Engineering, Evals & Security | 本番運用エンジニアリング、エバル、セキュリティ | [JA](https://anthropic-partners.skilljar.com/production-engineering-evals-security-japanese) | 22 màn |
| 5 | Accelerators & IP Contribution | アクセラレーターとIPコントリビューション | [JA](https://anthropic-partners.skilljar.com/accelerators-ip-contribution-japanese) | 24 màn |

<!-- skilljar:end -->
