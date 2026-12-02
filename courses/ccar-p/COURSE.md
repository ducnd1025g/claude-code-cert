# Khóa CCAR-P · Claude Certified Architect – Professional (CCAR-P)

Quy tắc riêng của khóa này. Quy tắc chung (người học, lệnh, cách hiển thị đề, cấu trúc dữ liệu) nằm ở `CLAUDE.md` gốc. Mọi đường dẫn dưới đây tính từ thư mục khóa `courses/ccar-p/`.

- Exam Guide chính thức **v1.1, hiệu lực từ 2026-12-07** (xác minh 2026-11-30): `exam-guide.md`, PDF gốc trên Skilljar: <https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946420/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf> (`course.json` → `exam_guide_url`). Đây là nguồn sự thật về phạm vi đề, trọng số và mục tiêu. Bản v1.0 (07/2026, `docs/..._v1.0_2026-07.pdf`) và v1.1 bản 11/2026 (63 câu, blueprint 17/13/19/16/14/14/7) **không dùng**; lưu v1.0 chỉ để đối chiếu với các ghi chú Skilljar.
- Ngày bắt đầu, ngày thi, trạng thái là dữ liệu cá nhân (`learner.json` → `courses.ccar-p`). Chốt ngày thi bằng `/khoa ngaythi ccar-p <ngày>`.
- Nên học **sau** CCDV-F, CCDV-P (và CCAR-F nếu có thời gian).
- Guide coi phạm vi **CCAR-F** (Architect – Foundations) là kiến thức nền (assumed knowledge). Khóa `ccar-f` có trong repo; người học không học CCAR-F thì nền thực tế lấy từ CCDV-F và CCDV-P.
- Điều kiện dự thi: các nguồn chính thức nói thi chỉ dành cho thành viên **Claude Partner Network** (email partner của domain công ty đã đăng ký). Xác nhận đủ điều kiện trước khi chốt ngày thi.
- Mục tiêu: đậu lần đầu, mock ≥ 80%.

## Thông tin đề thi

- 70 câu (60 tính điểm, 10 không tính), 120 phút, phí 175 USD, hiệu lực chứng chỉ 12 tháng.
- Câu hỏi dạng tình huống, chọn 1 hoặc chọn nhiều (mỗi câu ghi số đáp án cần chọn). Không có prerequisite bắt buộc (CCAR-F được khuyến nghị).
- Đậu ở scaled 720/1000; dự án quy đổi gần đúng thành 72% để so điểm luyện tập.
- Ngôn ngữ đề: **tiếng Anh, tiếng Nhật**, chọn khi đặt lịch (trang chính thức [Partner Certifications](https://anthropic-partners.skilljar.com/page/partner-certifications), xác minh 2026-11-30). Guide JA: trên Skilljar ([Partner Certifications](https://anthropic-partners.skilljar.com/page/partner-certifications)). Kiểm tra lại khi đăng ký Pearson.
- Khác CCDV-F / CCDV-P: đề kiểm tra **phán đoán của architect**, không phải viết code. Mỗi câu thường đưa một tình huống kèm artifact (sơ đồ kiến trúc, config, log / trace, kết quả eval, discovery notes, draft SLA, ADR, handoff package) và hỏi:
  - ràng buộc nào là **binding** (quyết định kiến trúc) và trade-off nào phải chấp nhận;
  - thành phần nào **hỏng trước**, lỗi nằm ở đâu;
  - control nào đóng đúng lỗ hổng mà không phá use case hợp lệ;
  - vì sao **từng phương án bị loại** đều sai.

## Domain và chủ đề chuẩn

| Mã | Domain | Trọng số | Chủ đề |
|---|---|---|---|
| **DESIGN** | Solution Design and Architecture | 18% | Task Delegation: Claude vs Humans · End-to-End Architecture Evaluation · Architectural Pattern Selection · Orchestrator & Subagent Decomposition · Value-Based Architectural Decisions · Deployment Surface & Agent Runtime Selection |
| **PROMPT** | Claude Models, Prompting, and Context Engineering | 13% | Model Tier Selection · System Prompt Diagnosis & Revision · Prompting Technique Selection · Context Composition & Token Economics · Cache Breakpoints & Reusable Packaging · Reasoning Effort & Context Lifecycle |
| **INTG** | Integration | 21% | Least-Privilege Tool Configuration · Authentication & Authorization Posture · Relieving the Binding Performance Constraint · Instrumentation & Monitoring Gaps · Retrieval Architecture Selection · Connection Mechanism Selection · Progressive Discovery vs Monolithic Context · Production Reliability Controls |
| **EVAL** | Evaluation, Testing, and Optimization | 17% | Evaluation Coverage Gaps · Deriving Evaluations from Business Processes · LLM-as-Judge Design & Bias · Experimental Design for Configuration Comparison · Root-Cause Isolation from Logs & Traces · Cost & Latency Optimization · Model Version Migration |
| **GOV** | Governance, Safety, and Risk Management | 16% | Guardrail Placement · Prompt Injection Surface & Controls · Risk Assessment & Ranking · Human-in-the-Loop Checkpoints · Architectural Controls for Compliance · Bias Source Identification & Mitigation |
| **STAKE** | Stakeholder Communication and Lifecycle Management | 7% | Unsupportable Commitments in Requirements & SLAs · Architecture Decision Records · Operational Handoff Completeness |
| **DEVX** | Developer Productivity and Operational Enablement | 8% | Packaging & Distributing Claude Code Workflows · Agent SDK & Claude Code Configuration · Accountability for AI-Generated Code |

39 chủ đề, mỗi chủ đề là một skill (task statement) trong `exam-guide.md` mục 5. Tên chủ đề rút gọn so với tên đầy đủ trong guide (vd "Task Delegation Between Claude and Humans" → `Task Delegation: Claude vs Humans`, "Progressive Discovery vs. Monolithic Context Loading" → `Progressive Discovery vs Monolithic Context`). `Tổng hợp` trong schedule là ngày ôn trộn; quiz ngày đó mặc định chuyển sang `weak`.

**Ngoài phạm vi** (guide không có danh sách loại trừ, dự án tự quy định): huấn luyện / fine-tune model; giá và hạn mức cụ thể của một gói thương mại để học thuộc; chi tiết UI Console / claude.ai; quản trị tổ chức thuần túy (billing, mời thành viên); kỹ năng bán hàng / go-to-market của partner track (demo, co-scoping với Applied AI team) trong Skilljar M4, vì guide Dec-7 chỉ thi discovery notes, SLA, ADR và handoff.

## Giao với khóa khác

Lộ trình gợi ý là thi CCDV-F và CCDV-P trước, nên phần lớn kiến thức kỹ thuật đã học. CCAR-P hỏi cùng kiến thức nhưng ở góc **đánh giá thiết kế và chọn ràng buộc**. Bảng gần đúng (đối chiếu chủ đề, không phải trùng hoàn toàn):

| Chủ đề CCAR-P | Khóa đã học |
|---|---|
| Orchestrator & Subagent Decomposition · Architectural Pattern Selection · Deployment Surface & Agent Runtime Selection | CCDV-P ARCH (Multi-Agent Orchestration, Architecture Selection, Durable Execution) · CCDV-F AGENT |
| Model Tier Selection · Prompting Technique Selection · System Prompt Diagnosis & Revision · Model Version Migration | CCDV-F MODEL, PROMPT |
| Context Composition & Token Economics · Cache Breakpoints & Reusable Packaging · Reasoning Effort & Context Lifecycle · Cost & Latency Optimization | CCDV-F MODEL (cost) · CCDV-P COST, ARCH (Context & Memory) |
| Production Reliability Controls · Retrieval Architecture Selection · Connection Mechanism Selection · Progressive Discovery vs Monolithic Context | CCDV-P INTG · CCDV-F TOOL (Capability Mechanism Selection) |
| Instrumentation & Monitoring Gaps · Root-Cause Isolation from Logs & Traces | CCDV-P OBS, DBG |
| Evaluation Coverage Gaps · Deriving Evaluations · LLM-as-Judge Design & Bias · Experimental Design | CCDV-P EVAL (Evaluation System Design, LLM-as-Judge, Online Quality Measurement) |
| Guardrail Placement · Prompt Injection Surface · Human-in-the-Loop Checkpoints · Least-Privilege · Authentication & Authorization Posture · Architectural Controls for Compliance | CCDV-P SEC · CCDV-F SEC |
| Packaging & Distributing Claude Code Workflows · Agent SDK & Claude Code Configuration · Accountability for AI-Generated Code | CCDV-P FLEET (Org-wide Agent Configuration, Unattended Agent Operations, AI Code Review Operations) · CCDV-F CC |
| **Mới, chưa có ở khóa nào**: Task Delegation · Value-Based Architectural Decisions · Risk Assessment & Ranking · Bias Source Identification · cả domain STAKE | |

## Ghi chú cho `ccd-tutor`

- Nền tảng riêng của người học: `learner.md`. Mặc định coi người học đã/đang học CCDV-F và CCDV-P: phần **kỹ thuật** (cache, retry, guardrail, eval) chỉ nhắc lại ngắn và trỏ sang note của CCDV-F / CCDV-P; dạy kỹ phần **chưa có ở khóa nào** và phần khác góc nhìn.
- Điểm yếu dự đoán:
  - So sánh **deployment surface** (Anthropic API với Bedrock / Vertex AI / Microsoft Foundry): feature availability lag, data residency so với zero-data-retention, ai sở hữu agent runtime và session state, sandboxing, data custody. Guide kiểm tra rất kỹ (câu mẫu 1).
  - **Ràng buộc binding** và trade-off chấp nhận được: học cách gạch từng ràng buộc (hard constraint, preference, nice-to-have) trước khi chọn.
  - **Compliance** (GDPR / HIPAA / FedRAMP ở mức ý tưởng): map nghĩa vụ → control → bằng chứng (residency, retention, redaction PII, audit log, tenant isolation).
  - **Thiết kế thí nghiệm** (số trial mỗi case để tách hiệu ứng config khỏi variance giữa các lần chạy), thiên vị của LLM-as-judge (position, verbosity, self-preference, drift).
  - **Domain STAKE** (SLA không thể cam kết, ADR, handoff / runbook): thường ít kinh nghiệm vai architect với stakeholder; giải thích bằng ví dụ cụ thể (SLA "99.9% chính xác" mà kiến trúc không đo được, ADR nói quá chắc về hành vi model).
- Mục "Kiến thức trọng tâm" chỉ ra skill nào trong `exam-guide.md` mục 5 mà nó phục vụ. Bám 3 câu mẫu mục 7: câu 1 (surface và runtime: ràng buộc residency loại phương án), câu 2 (idempotency key khi retry gặp tool có side effect), câu 3 (đặt HITL gate theo reversibility và stakes, gate cho bước bất khả đảo là control tất định).
- Tính năng beta / mới hơn guide (12/2026): Claude Managed Agents, permission modes (`auto`, `dontAsk`, `bypassPermissions`), plugin marketplace / managed settings, memory tool, context editing, Microsoft Foundry. Ghi "(beta)" hoặc "(mới — chưa chắc có trong đề)", thêm vào `notes/release-updates.md`, không dùng làm đáp án đúng trong phần bẫy. Tên tham số, model ID, beta header phải kiểm tra lại bằng docs hiện hành.
- Bài nên có phần "vì sao từng phương án khác sai", vì đề CCAR-P được viết để loại phương án theo ràng buộc.
- Cuối note thêm 1 dòng "→ trùng với: <chủ đề CCDV-F / CCDV-P>" khi có.
- Tài liệu bổ trợ **nếu người học đã đọc bằng `/skilljar`** (note Skilljar là dữ liệu cá nhân, không có trong repo; kiểm tra file tồn tại trước khi dẫn): các ghi chú của prep course CCAR-P tiếng Nhật (viết lúc blueprint còn v1.0), bản đồ sang domain Dec-7:

| Note | Nội dung | Domain / chủ đề Dec-7 |
|---|---|---|
| `notes/skilljar-ccar-p-m1.md` (M1 Claude Platform & Solution Design — **bản tiếng Anh**, theo blueprint Dec-7) | Phân rã việc Claude / hệ thống / người, chọn pattern (workflow vs agent, multi-agent), reference architecture và RAG, chọn model & context, prompting như kiến trúc (cache, output contract, Skills), entry point và delivery route (API / Bedrock / Vertex / Foundry) | **DESIGN** (Task Delegation, Architectural Pattern Selection, Orchestrator & Subagent Decomposition, End-to-End Architecture Evaluation, Deployment Surface & Agent Runtime Selection) · **PROMPT** (Model Tier Selection, Cache Breakpoints & Reusable Packaging, System Prompt Diagnosis, Prompting Technique Selection) · **INTG** (Retrieval Architecture Selection) |
| `notes/skilljar-ccar-p-m2.md` (M2 エンタープライズ統合と本番運用) | Eval làm acceptance criteria, POC → production (cost, latency, reliability), sizing và feasibility, tích hợp enterprise (SSO/OAuth, PII, instrumentation), A/B và observability | **EVAL** (Deriving Evaluations, Coverage Gaps, Experimental Design, Cost & Latency) · **INTG** (Production Reliability Controls, Authentication & Authorization Posture, Instrumentation & Monitoring Gaps) · **DESIGN** (End-to-End Architecture Evaluation, Value-Based) · **GOV** (Compliance) |
| `notes/skilljar-ccar-p-m3.md` (M3 責任あるAI、安全性、リスク) | Training so với application layer, risk và failure mode, đặt screening / authorization (fail-closed), fairness và decision log, route review theo mức quan trọng, compliance control ledger | **GOV** (Guardrail Placement, Risk Assessment & Ranking, Human-in-the-Loop Checkpoints, Bias Source, Architectural Controls for Compliance, Prompt Injection Surface) |
| `notes/skilljar-ccar-p-m4.md` (M4 ステークホルダー、ライフサイクル、GTM) | Discovery, trade-off và demo, feedback loop và SLA, tài liệu bàn giao / ADR, chọn entry point (Direct API / Bedrock / Vertex) và outcome document | **STAKE** (Unsupportable Commitments, ADR, Handoff) · **DESIGN** (Deployment Surface & Agent Runtime Selection, Value-Based). Phần GTM / partner track ngoài phạm vi Dec-7 (xem mục Ngoài phạm vi) |
| `notes/skilljar-ccar-p-m5.md` (M5 チームイネーブルメント) | Cấu hình tool và môi trường cho team, phân phối Skills / plugin, kỷ luật review output AI, hỗ trợ debug vận hành | **DEVX** (Packaging & Distributing, Agent SDK & Claude Code Configuration, Accountability for AI-Generated Code) · **EVAL** (Root-Cause Isolation) |

  M1 bản tiếng Nhật báo "This lesson is not available to you" (2026-11-30), nên đọc **bản tiếng Anh** `/claude-platform-solution-design` (34 màn). PROMPT còn thiếu 2 chủ đề chưa có note: Context Composition & Token Economics, Reasoning Effort & Context Lifecycle (một phần có trong màn Model & Context của M1) — soạn bổ sung từ docs chính thức. Các note M2–M5 có "bản đồ → CCDV-P" ở đầu file; với khóa này đọc theo bảng trên.

## Quy tắc ra đề (`ccd-examiner`)

- Đọc `exam-guide.md` mục 5 và 7 trước khi ra mock/full/diagnostic; mỗi câu gắn được với một skill trong mục 5.
- **Mô phỏng câu mẫu mục 7**: tình huống nghiệp vụ cụ thể có số liệu và ràng buộc rõ ràng (ngành tài chính, y tế, bán lẻ...), một hoặc hai artifact (log / trace, config, sơ đồ mô tả bằng text, kết quả eval, đoạn ADR / SLA), bốn phương án dài 1–2 câu, mỗi phương án có một **lý do** đi kèm. Câu hỏi dạng "phương án nào nêu đúng ràng buộc quyết định và trade-off phải chấp nhận", "thay đổi nào sửa trực tiếp nhất mà không gây lỗi ở chỗ khác", "control nào đóng đường lạm dụng mà không phá use case hợp lệ".
- Distractor dựa trên hiểu lầm có thật:
  - chọn theo mong muốn (hosted runtime, feature mới nhất) mà bỏ qua ràng buộc cứng (residency); nhầm zero-data-retention (giữ bao lâu) với data residency (xử lý ở đâu);
  - retry mọi lỗi mà không có idempotency key; đẩy tác vụ có side effect vào batch; kéo dài timeout thay vì chặn trùng;
  - dùng chỉ dẫn trong prompt thay cho control tất định; dùng confidence tự báo của model làm gate cho hành động không đảo ngược;
  - log / review sau khi chạy thay cho chặn trước; đặt gate ở mọi tool call (hàng đợi ngập, rubber-stamping);
  - đổi model to hơn để vá lỗi retrieval hoặc dữ liệu; nhồi cả corpus vào context khi corpus lớn;
  - so sánh hai config bằng một lần chạy mỗi case; tin judge chưa calibration; bỏ qua bias position / verbosity / self-preference;
  - eval suite chỉ đo accuracy, thiếu groundedness / cost / safety / security;
  - cam kết SLA mà kiến trúc không đo hoặc không đảm bảo được; ADR nói quá chắc chắn về hành vi model;
  - `bypassPermissions` trong CI không có sandbox; code do AI viết không có owner chịu trách nhiệm review.
- **Phân bổ câu** theo trọng số 18/13/21/17/16/7/8 (largest remainder; khi hòa phần dư thì ưu tiên domain có trọng số lớn hơn):
  - 20 câu: DESIGN 4 · PROMPT 3 · INTG 4 · EVAL 3 · GOV 3 · STAKE 1 · DEVX 2.
  - 60 câu: DESIGN 11 · PROMPT 8 · INTG 13 · EVAL 10 · GOV 9 · STAKE 4 · DEVX 5.
  - `diagnostic` 20 câu: như đề 20 câu, độ khó 3.
- **Thang độ khó** (ví dụ cho khóa này): 1 nhận ra nguyên tắc (least-privilege là gỡ tool thừa; retry gặp side effect cần idempotency) · 3 một ràng buộc binding và một trade-off phải chấp nhận (như câu mẫu 1) · 5 nhiều ràng buộc xung đột, phải loại từng phương án vì lý do khác nhau, hoặc đọc trace và chọn nguyên nhân gốc (prompt / retrieval / tool / model) · 6 một tình huống nhiều artifact trải nhiều domain (vd sự cố sau migration model: eval suite thiếu chiều đo, cache miss, SLA đã cam kết, handoff thiếu runbook).
- **Ngôn ngữ**: theo `languages.quiz` của người học (`learner.json`; đề thật có tiếng Anh và tiếng Nhật). Khác `en` → mock cuối và full: khoảng 30% câu tiếng Anh theo văn phong mục 7 Exam Guide (câu dài, mỗi phương án có mệnh đề lý do).

## Lịch và mock

- Chưa có lịch. Khi lập lịch (`ccd-coach` replan) dùng: mock 20 câu (40 phút) `mock-1` … `mock-4` (độ khó 1–4), full mock 60 câu (105 phút) `full-1`, cộng ngày ôn trộn `Tổng hợp`. Đề xuất, chốt khi replan.
- Target đề xuất: mock-1 55% · mock-2 62% · mock-3 68% · mock-4 72% · full-1 75%.
- Ngưỡng sẵn sàng (`pass_score_pct` = 72): < 65% chưa sẵn sàng · 65–71% sát ngưỡng · 72–81% khá · ≥ 82% sẵn sàng.
- Trước ngày thi 2 tuần: đăng ký Pearson (chốt `exam_date`), tải lại Exam Guide kiểm tra version mới (guide ghi "subject to change without notice"), kiểm tra ngôn ngữ đề và điều kiện partner.

<!-- skilljar:start -->

## Tài liệu Skilljar (prep course)

> Sinh tự động từ `.claude/skills/skilljar/paths.json` bằng `python scripts/skilljar_index.py`, đừng sửa tay. Trạng thái đã đọc và link note xem ở trang web của khóa (`notes/html/skilljar.html`). Tên EN ghi "(suy ra)" là đặt theo slug URL, chưa đối chiếu tiêu đề chính thức.

**Path `ccar-p`:** [CCAR-P prep course (日本語)](https://anthropic-partners.skilljar.com/path/claude-certified-architect-professional-prep-course-japanese)

| # | Tên tiếng Anh | Tên tiếng Nhật | Link | Quy mô |
|---|---|---|---|---|
| 1 | Claude Platform & Solution Design | Claudeプラットフォームとソリューション設計 | [JA](https://anthropic-partners.skilljar.com/claude-platform-solution-design-japanese) · [EN](https://anthropic-partners.skilljar.com/claude-platform-solution-design) | 34 màn |
| 2 | Enterprise Integration & Production (suy ra) | エンタープライズ統合と本番運用 | [JA](https://anthropic-partners.skilljar.com/enterprise-integration-production-japanese) |  |
| 3 | Responsible AI, Safety & Risk for Architects (suy ra) | 責任あるAI、安全性、リスク | [JA](https://anthropic-partners.skilljar.com/responsible-ai-safety-risk-for-architects-japanese) |  |
| 4 | Stakeholder Engagement, Lifecycle & Go-to-Market (suy ra) | ステークホルダーエンゲージメント、ライフサイクル、Go-to-Market | [JA](https://anthropic-partners.skilljar.com/stake-holder-engagement-lifecycle-gtm-japanese) |  |
| 5 | Team Enablement and Operational Productivity (suy ra) | チームイネーブルメントと運用面の生産性 | [JA](https://anthropic-partners.skilljar.com/team-enablement-and-operational-productivity-japanese) |  |

<!-- skilljar:end -->
