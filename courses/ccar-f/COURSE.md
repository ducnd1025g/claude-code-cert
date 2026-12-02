# Khóa CCAR-F · Claude Certified Architect – Foundations (CCAR-F)

Quy tắc riêng của khóa này. Quy tắc chung (người học, lệnh, cách hiển thị đề, cấu trúc dữ liệu) nằm ở `CLAUDE.md` gốc. Mọi đường dẫn dưới đây tính từ thư mục khóa `courses/ccar-f/`.

- Exam Guide chính thức **v1.1, hiệu lực từ tháng 11/2026** (mã kỳ thi CCAR-F, 42 trang, tra 2026-12-02): `exam-guide.md`, PDF gốc trên Skilljar: <https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946250/Claude_Certified_Architect_-_Foundations_Exam_Guide.pdf> (`course.json` → `exam_guide_url`). Đây là nguồn sự thật về phạm vi đề, trọng số và mục tiêu. Guide ghi "subject to change without notice"; guide của CCDV-F, CCDV-P, CCAR-P trong repo hiệu lực từ 2026-12-07 còn guide này chỉ ghi "Effective November 2026", nên **kiểm tra lại có bản mới không** trước khi chốt ngày thi.
- Ngày bắt đầu, ngày thi, trạng thái là dữ liệu cá nhân (`learner.json` → `courses.ccar-f`). Chốt ngày thi bằng `/khoa ngaythi ccar-f <ngày>`; lịch lập khi chạy `/khoa batdau ccar-f` (`ccd-coach` replan, tính tổng phút của mọi khóa).
- Thứ tự gợi ý: học **sau** CCDV-F và CCDV-P, **trước** CCAR-P. CCAR-F là kiến thức nền (assumed knowledge) của CCAR-P (`courses/ccar-p/`, xem mục "Giao với khóa khác").
- Guide không nêu ngôn ngữ đề, chưa thấy bản tiếng Nhật trên Skilljar, không nêu điều kiện dự thi (CCAR-P ghi nguồn chính thức nói chỉ dành cho thành viên Claude Partner Network). Kiểm tra khi đăng ký Partner Academy / Pearson VUE.
- Mục tiêu: đậu lần đầu, mock ≥ 80%.

## Thông tin đề thi

- **60 câu** (guide không nhắc câu không tính điểm), **120 phút**, phí 125 USD, chứng chỉ hiệu lực 12 tháng.
- **4 scenario chọn ngẫu nhiên từ bank 6 scenario**; mỗi scenario là bối cảnh production cho một nhóm câu. Guide không nêu số câu mỗi scenario (dự án giả định chia đều, khoảng 15 câu).
- Dạng câu: multiple-choice và multiple-response, mỗi câu ghi số đáp án cần chọn. 12 câu mẫu của guide đều 4 lựa chọn, chọn 1.
- Đậu ở scaled 720/1000; dự án quy đổi gần đúng thành 72% để so điểm luyện tập (không phải công thức chính thức). Báo cáo điểm có % đúng theo domain nhưng chỉ tổng scaled score quyết định đậu / trượt.
- Thi lại: chờ 14 / 30 / 90 ngày sau lần trượt 1 / 2 / 3; tối đa 4 lần trong 12 tháng; mỗi lần đều mất phí. Hủy / dời: OnVUE tới 1 giờ trước, test center 48 giờ trước.
- Đề kiểm tra **phán đoán của solution architect về tradeoff**, không phải viết code dài. Mỗi câu thường đưa một triệu chứng production cụ thể (log, tỷ lệ %, số file) và hỏi "thay đổi nào hiệu quả nhất", "bước đầu tiên hiệu quả nhất", "nguyên nhân gốc nhiều khả năng nhất". Đáp án đúng thường là cách **tương xứng (proportionate)**: sửa đúng nguyên nhân gốc, ít hạ tầng nhất; các phương án sai thường là xác suất thay cho tất định, quá phức tạp, giải quyết vấn đề khác, hoặc tính năng không tồn tại.
- **Ngoài phạm vi** (guide mục 17): fine-tuning / training; authentication, billing, quản trị tài khoản API; chi tiết ngôn ngữ / framework lập trình; deploy / host MCP server (hạ tầng, mạng, container); kiến trúc nội bộ, training, trọng số của Claude; Constitutional AI, RLHF; embedding và vector database; computer use; vision / phân tích ảnh; streaming API và SSE; rate limit, quota, tính giá API; OAuth, xoay API key, giao thức xác thực; cấu hình cloud provider (AWS, GCP, Azure); benchmark model; chi tiết triển khai prompt caching (chỉ cần biết có tồn tại); thuật toán đếm token. Khác CCDV-F / CCDV-P: các mục streaming, caching, credential, rate limit **không** vào đề khóa này.

## Domain và chủ đề chuẩn

| Mã | Domain | Trọng số | Chủ đề (task statement trong guide) |
|---|---|---|---|
| **ARCH** | Agentic Architecture & Orchestration | 27% | 1.1 Agentic Loop & stop_reason · 1.2 Coordinator-Subagent Orchestration · 1.3 Subagent Invocation & Context Passing · 1.4 Workflow Enforcement & Handoff · 1.5 Agent SDK Hooks · 1.6 Task Decomposition Strategy · 1.7 Session Resume & Fork |
| **TOOL** | Tool Design & MCP Integration | 18% | 2.1 Tool Interface Descriptions · 2.2 MCP Structured Error Responses · 2.3 Tool Distribution & tool_choice · 2.4 MCP Server Integration · 2.5 Built-in Tool Selection |
| **CODE** | Claude Code Configuration & Workflows | 20% | 3.1 CLAUDE.md Hierarchy & Modularity · 3.2 Slash Commands & Skills · 3.3 Path-Specific Rules · 3.4 Plan Mode vs Direct Execution · 3.5 Iterative Refinement Techniques · 3.6 Claude Code in CI/CD |
| **PROMPT** | Prompt Engineering & Structured Output | 20% | 4.1 Explicit Criteria & False Positives · 4.2 Few-Shot Prompting · 4.3 Structured Output via tool_use · 4.4 Validation, Retry & Feedback Loops · 4.5 Message Batches Strategy · 4.6 Multi-Instance & Multi-Pass Review |
| **CTX** | Context Management & Reliability | 15% | 5.1 Long-Conversation Context Preservation · 5.2 Escalation & Ambiguity Resolution · 5.3 Multi-Agent Error Propagation · 5.4 Large Codebase Context Management · 5.5 Human Review & Confidence Calibration · 5.6 Provenance & Multi-Source Synthesis |

30 chủ đề, mỗi chủ đề là một task statement trong `exam-guide.md` mục 5 (7 + 5 + 6 + 6 + 6), đúng thứ tự trong `course.json`. Tên chủ đề rút gọn so với tên đầy đủ trong guide (vd "Design and implement agentic loops for autonomous task execution" → `Agentic Loop & stop_reason`). `Tổng hợp` trong schedule là ngày ôn trộn; quiz ngày đó mặc định chuyển sang `weak`.

**Nhóm flashcard** (12 nhóm trong `course.json` → `flashcard_groups`) và task statement gợi ý cho từng nhóm:

| Nhóm | Task statement |
|---|---|
| Agentic Loop & SDK | 1.1 · 1.3 |
| Multi-Agent Orchestration | 1.2 · 1.6 · 5.3 |
| Hooks & Enforcement | 1.4 · 1.5 |
| Tool Design & tool_choice | 2.1 · 2.3 · 2.5 |
| MCP Config & Errors | 2.2 · 2.4 |
| CLAUDE.md, Rules & Skills | 3.1 · 3.2 · 3.3 |
| Plan Mode & CLI/CI | 3.4 · 3.5 · 3.6 |
| Prompting & Few-Shot | 4.1 · 4.2 |
| Structured Output & Validation | 4.3 · 4.4 |
| Batches & Review Architecture | 4.5 · 4.6 |
| Context & Sessions | 1.7 · 5.1 · 5.4 |
| Escalation, HITL & Provenance | 5.2 · 5.5 · 5.6 |

**6 scenario** (guide mục 5; "primary domains" do guide ghi, cột task statement là gợi ý của dự án dựa trên primary domains và 12 câu mẫu):

| Scenario | Primary domains | Task statement hay gặp |
|---|---|---|
| S1 Customer Support Resolution Agent | ARCH · TOOL · CTX | 1.1 · 1.4 · 1.5 · 2.1 · 2.2 · 2.3 · 5.1 · 5.2 |
| S2 Code Generation with Claude Code | CODE · CTX | 3.1 · 3.2 · 3.3 · 3.4 · 3.5 · 5.4 |
| S3 Multi-Agent Research System | ARCH · TOOL · CTX | 1.2 · 1.3 · 1.6 · 2.2 · 2.3 · 5.1 · 5.3 · 5.6 |
| S4 Developer Productivity with Claude | TOOL · CODE · ARCH | 2.4 · 2.5 · 3.4 · 1.6 · 1.7 · 5.4 |
| S5 Claude Code for Continuous Integration | CODE · PROMPT | 3.6 · 3.5 · 4.1 · 4.2 · 4.5 · 4.6 |
| S6 Structured Data Extraction | PROMPT · CTX | 4.2 · 4.3 · 4.4 · 4.5 · 5.5 |

## Giao với khóa khác

Lộ trình gợi ý là thi CCDV-F và CCDV-P trước, nên phần lớn kiến thức kỹ thuật đã học; CCAR-F hỏi cùng kiến thức ở góc **quyết định kiến trúc và cấu hình**, và có một số mảng chỉ guide này nhấn mạnh. Bảng gần đúng (đối chiếu chủ đề, không trùng hoàn toàn):

| Task statement CCAR-F | CCDV-F / CCDV-P đã học | Liên quan CCAR-P |
|---|---|---|
| 1.1 · 1.3 · 1.7 (agent loop, subagent, session) | CCDV-F AGENT (Agent SDK Construction and Hooks, Agent Pattern Diagnosis) · CCDV-P ARCH (Multi-Agent Orchestration, Durable Execution and State Management) | Orchestrator & Subagent Decomposition · Agent SDK & Claude Code Configuration |
| 1.2 · 1.6 (coordinator, decomposition) | CCDV-F AGENT (Architecture and Runtime Selection) · CCDV-P ARCH (Multi-Agent Orchestration, Architecture Selection at Scale) | Architectural Pattern Selection · Orchestrator & Subagent Decomposition |
| 1.4 · 1.5 (enforcement, hooks) | CCDV-F AGENT (hooks) · SEC (Deterministic Guardrails and Least Privilege) · CCDV-P SEC (Runtime Guardrail Systems) | Guardrail Placement · Human-in-the-Loop Checkpoints |
| 2.1 · 2.3 (tool design, distribution) | CCDV-F TOOL (Tool Design and Response Shaping, Capability Mechanism Selection) | Least-Privilege Tool Configuration |
| 2.2 · 5.3 (error handling, propagation) | CCDV-F APP (Integration Resilience) · TOOL · CCDV-P INTG (Reliability Engineering for Claude Services) | Production Reliability Controls |
| 2.4 · 2.5 (MCP, built-in tools) | CCDV-F TOOL (MCP Server Development and Integration) · CC (Claude Code Operation) · CCDV-P INTG (Production MCP and Change Management) | Connection Mechanism Selection |
| 3.1 – 3.6 (Claude Code) | CCDV-F CC (Operation, Customization and Extension) · APP (Configuration and SDLC Integration) · CCDV-P FLEET (Organization-Wide Coding Agent Configuration, Unattended and Event-Driven Agent Operations) | Packaging & Distributing Claude Code Workflows · Accountability for AI-Generated Code |
| 4.1 · 4.2 · 4.3 · 4.4 (prompt, structured output) | CCDV-F PROMPT (Prompt Revision, Structured Output and Defensive Parsing) | System Prompt Diagnosis & Revision · Prompting Technique Selection |
| 4.5 (batches) | CCDV-F MODEL (Cost Diagnosis and Optimization) · APP (Messages API Mechanics) · CCDV-P COST | Cost & Latency Optimization |
| 4.6 (multi-pass review) | CCDV-P FLEET (Verification and AI Code Review Operations) | Accountability for AI-Generated Code |
| 5.1 · 5.4 (context) | CCDV-F PROMPT (Context Management for Long-Running Sessions) · CCDV-P ARCH (Context and Memory Architecture) | Progressive Discovery vs Monolithic Context · Context Composition & Token Economics |
| 5.5 · 5.6 (review, provenance) | CCDV-F EVAL (Evaluation Design) · PROMPT (Grounding and Source Citation) · CCDV-P EVAL (Online Quality Measurement) | Evaluation Coverage Gaps · LLM-as-Judge Design & Bias |
| **Nhấn mạnh riêng của CCAR-F** (ít hoặc không có ở CCDV): 1.6 decomposition · 2.5 chọn Grep / Glob / Edit · 3.4 plan mode · 3.5 interview pattern · 4.1 explicit criteria · 4.4 `detected_pattern`, semantic validation · 5.2 escalation · 5.4 scratchpad, manifest · 5.5 stratified sampling, field-level confidence | | |

## Ghi chú cho `ccd-tutor`

- Nền tảng riêng của người học: `learner.md`. Mặc định coi người học đã học hoặc đang học CCDV-F / CCDV-P: phần kỹ thuật trùng (agent loop, tool use, MCP, hook, `CLAUDE.md`, cache, retry) chỉ nhắc ngắn và **trỏ sang note CCDV-F / CCDV-P**; dạy kỹ phần "nhấn mạnh riêng" ở bảng trên và phần **góc nhìn đề thi**: chọn phương án tương xứng, loại phương án vì sao sai.
- Điểm yếu dự đoán:
  - **Tất định hay xác suất**: khi nào phải dùng hook / prerequisite gate thay vì prompt (câu mẫu 1, 8).
  - **Gốc rễ hay triệu chứng**: đọc log để thấy lỗi ở coordinator (decomposition hẹp) chứ không phải subagent (câu mẫu 7); description tool nghèo nàn trước khi nghĩ tới routing layer (câu mẫu 2).
  - **Calibration**: vì sao sentiment và confidence tự báo không phải proxy tốt cho độ phức tạp ca (câu mẫu 3), nhưng field-level confidence **calibrate bằng labeled set** thì dùng được (5.5).
  - **Attention dilution** không chữa bằng context window lớn hơn (câu mẫu 12); self-review cùng session kém hơn instance độc lập (4.6).
  - Chi tiết cấu hình dễ nhớ nhầm: `.claude/commands/` (chia sẻ qua git) so với `~/.claude/commands/`; `.mcp.json` (project) so với `~/.claude.json` (user); `paths:` glob trong `.claude/rules/` so với `CLAUDE.md` theo thư mục (câu mẫu 4, 6).
- Mục "Kiến thức trọng tâm" chỉ ra task statement nào trong `exam-guide.md` mục 5 mà nó phục vụ (vd "Task Statement 1.4"). Bám 12 câu mẫu mục 7 (PDF §9): mỗi câu dạy một nguyên tắc (xem phần trên); đề thật hỏi theo kiểu "cách nào hiệu quả nhất", nên mỗi note phải có phần **vì sao từng phương án khác sai**.
- Mỗi note có bài **lab nhỏ** khi lịch ghi "lab", bám 4 Preparation Exercises của guide (mục 6 trong `exam-guide.md`): (1) multi-tool agent có escalation, (2) cấu hình Claude Code cho team, (3) pipeline trích xuất có validation-retry và batch, (4) multi-agent research có error propagation và provenance. Dùng Agent SDK (Python hoặc TypeScript) và Claude Code thật.
- Có thể so sánh với nền tảng người học quen (theo `learner.md`) để dễ nhớ, không thay cho tài liệu chính thức: hook / prerequisite gate (tất định) so với prompt (hướng dẫn); Message Batches (bất đồng bộ, không chặn); cây CLAUDE.md user / project / directory (phân tầng cấu hình).
- **Tên trong guide có thể khác docs hiện hành.** Đề thi theo guide nên **đáp án theo guide**, nhưng tutor phải đối chiếu docs chính thức hiện hành (code.claude.com, platform.claude.com, modelcontextprotocol.io) trước khi viết "cách làm hiện nay", và ghi chỗ lệch vào `notes/release-updates.md` (cột "Nguyên tắc vẫn thi"). Cần kiểm tra:
  - "**Task tool**" để spawn subagent và yêu cầu `allowedTools` có `"Task"`: tên tool và tên cấu hình trong Agent SDK / Claude Code hiện hành có thể khác;
  - `fork_session` (và cờ tương đương khi dùng CLI), `--resume <session-name>`;
  - `--output-format json` và `--json-schema` của CLI `-p`;
  - `.claude/commands/` so với `.claude/skills/` (cách hai cơ chế được gộp hay phân biệt hiện nay), frontmatter `context: fork`, `allowed-tools`, `argument-hint`, `paths:` của `.claude/rules/`;
  - `errorCategory`, `isRetryable`, `retriable` là **quy ước metadata của guide**, không phải trường bắt buộc của đặc tả MCP (đặc tả chỉ có `isError`); nói rõ khi dạy;
  - "strict mode" của JSON schema / strict tool use, `tool_choice` các giá trị, giới hạn Message Batches (50%, 24 giờ, `custom_id`).
- Tính năng beta / mới hơn guide (11/2026): ghi "(beta)" hoặc "(mới — chưa chắc có trong đề)", thêm vào `notes/release-updates.md`, không dùng làm đáp án đúng trong phần bẫy. Tên tham số, model ID, beta header phải kiểm tra lại bằng docs hiện hành.
- Cuối note thêm 2 dòng: "→ trùng với: <chủ đề CCDV-F / CCDV-P>" và "→ CCAR-P: <chủ đề liên quan>" (xem bảng "Giao với khóa khác").
- Flashcard: bám 12 nhóm trong `course.json`; ngôn ngữ thẻ theo hồ sơ người học (`/hoso`), thuật ngữ giữ tiếng Anh. Thẻ kiểu "sai nên chọn gì" (vd "Hook hay prompt khi cần đảm bảo tuân thủ? → hook") học tốt hơn thẻ định nghĩa suông.

## Quy tắc ra đề (`ccd-examiner`)

- Đọc `exam-guide.md` mục 5 và 7 trước khi ra mock/full/diagnostic; mỗi câu gắn được với **một task statement** trong mục 5 và **một trong 6 scenario**.
- **Mô phỏng câu mẫu mục 7**: mở đầu bằng một triệu chứng production cụ thể có số liệu ("12% of cases", "55% first-contact resolution", "14 files", "85% simple fact-checks", "40% latency") hoặc một đoạn log của coordinator / tool; hỏi "thay đổi nào hiệu quả nhất", "bước đầu tiên hiệu quả nhất", "nguyên nhân gốc nhiều khả năng nhất", "cách tiếp cận nào cho phép phục hồi thông minh". 4 lựa chọn A–D, chọn 1; thỉnh thoảng thêm câu **chọn nhiều** (「2 つ選択」) vì guide ghi đề có multiple-response (khoảng 10–15% câu ở mock cuối và full; 12 câu mẫu của guide không có câu nào).
- **Scenario**: mỗi đề gom câu theo scenario, mở đầu mỗi nhóm bằng mô tả scenario (rút gọn từ mục 5 của guide). Mock 20 câu: 4 scenario × 5 câu. Full mock 60 câu: 4 scenario × 15 câu. Chọn 4 trong 6 scenario sao cho: (a) bảng phân bổ domain dưới đây vẫn đạt; domain PROMPT chỉ là primary của S5, S6, nên nếu hai scenario này không được chọn thì đặt câu 4.x vào scenario khác một cách tự nhiên (vd few-shot cho escalation ở S1, structured output cho subagent ở S3); (b) qua `mock-1` … `mock-4` mỗi scenario xuất hiện ≥ 2 lần; (c) `full-1` chọn ngẫu nhiên như đề thật.
- **Phân bổ câu** theo trọng số 27/18/20/20/15 (largest remainder; phần dư .4 / .6 nên TOOL được +1):

  | Domain | Trọng số | 20 câu (chính xác → làm tròn) | 60 câu (chính xác → làm tròn) |
  |---|---|---|---|
  | ARCH | 27% | 5.4 → 5 | 16.2 → 16 |
  | TOOL | 18% | 3.6 → 3 + 1 phần dư lớn nhất = **4** | 10.8 → 10 + 1 = **11** |
  | CODE | 20% | 4.0 → 4 | 12.0 → 12 |
  | PROMPT | 20% | 4.0 → 4 | 12.0 → 12 |
  | CTX | 15% | 3.0 → 3 | 9.0 → 9 |
  | Tổng | 100% | 20 | 60 |

  - 20 câu: ARCH 5 · TOOL 4 · CODE 4 · PROMPT 4 · CTX 3.
  - 60 câu: ARCH 16 · TOOL 11 · CODE 12 · PROMPT 12 · CTX 9. Phủ cả 30 task statement, mỗi task ≥ 1 câu.
  - `diagnostic` 20 câu: như đề 20 câu, độ khó 3, mỗi domain chọn các task statement khác nhau, không lặp task trong cùng đề.
- Distractor dựa trên hiểu lầm có thật (ghi lý do sai trong file giải thích):
  - **Prompt thay cho cơ chế tất định**: thêm chỉ dẫn "bắt buộc" vào system prompt, thêm few-shot, hoặc tin vào việc model "luôn tuân thủ" khi quy tắc nghiệp vụ cần đảm bảo (xác minh danh tính trước hoàn tiền, chặn hoàn tiền > ngưỡng); đáp án đúng là hook hoặc prerequisite gate lập trình.
  - **Tín hiệu tự báo làm cổng escalation hoặc review**: self-reported confidence (1–10), sentiment analysis, classifier huấn luyện trên ticket lịch sử; đáp án đúng là tiêu chí escalation tường minh kèm few-shot (hoặc confidence đã calibrate trên labeled set ở 5.5).
  - **Over-engineering khi câu hỏi hỏi "bước đầu tiên"**: routing layer / classifier chọn tool theo từ khóa, gộp hai tool thành một `lookup_entity`, hạ tầng ML trước khi thử sửa prompt hay description.
  - **Cửa sổ ngữ cảnh lớn hơn / model cao cấp hơn** để chữa attention dilution (PR 14 file); bắt dev tách PR; chạy 3 lần rồi chỉ giữ lỗi xuất hiện ≥ 2 lần (làm mất lỗi thật).
  - **Tính năng hoặc cờ không tồn tại**: `CLAUDE_HEADLESS`, `--batch`, `.claude/config.json` có mảng `commands`, chuyển hướng stdin `< /dev/null` thay cho `-p`.
  - **Đổ lỗi cho tầng dưới** trong khi log chỉ ra coordinator phân rã quá hẹp; synthesis agent / search agent "chưa đủ rộng".
  - **Xử lý lỗi sai kiểu**: trạng thái chung "search unavailable"; trả kết quả rỗng đánh dấu thành công; dừng cả workflow vì một lỗi; retry mọi lỗi như nhau (lỗi validation, business); nhầm lỗi truy cập với kết quả rỗng hợp lệ.
  - **Batch API cho việc chặn luồng** (pre-merge check), "timeout fallback sang real-time", hoặc cho rằng batch không đối chiếu được kết quả (quên `custom_id`).
  - **Cấp thừa công cụ**: đưa mọi web search tool cho synthesis agent, 18 tool cho một agent; subagent mặc định "kế thừa" context của coordinator.
  - **Cấu hình sai tầng**: lệnh dùng chung đặt ở `~/.claude/commands/`; chỉ dẫn của team đặt ở `~/.claude/CLAUDE.md`; quy ước theo kiểu file đặt ở `CLAUDE.md` thư mục con (không phủ được file rải rác) hoặc ở skill (cần gọi tay).
  - **Plan mode dùng sai**: chạy thẳng cho việc kiến trúc ("sẽ đổi sang plan mode nếu gặp phức tạp"), hoặc plan mode cho sửa một dòng.
  - **Schema và validation**: field `required` buộc model bịa giá trị; tin rằng strict schema ngăn lỗi ngữ nghĩa (tổng không khớp); retry khi thông tin không có trong tài liệu; accuracy tổng 97% che mất loại tài liệu / field yếu; tự review trong cùng session thay cho instance độc lập.
  - **Mất provenance**: tóm tắt nén làm mất claim-source; chọn đại một trong hai số liệu mâu thuẫn; thiếu ngày xuất bản nên coi chênh lệch thời gian là mâu thuẫn.
- **Thang độ khó** (ví dụ cho khóa này): 1 nhận ra cơ chế (`stop_reason` `tool_use` thì tiếp tục, `end_turn` thì dừng; `-p` cho CI; `.claude/commands/` cho lệnh dùng chung) · 3 một triệu chứng, một nguyên nhân gốc, bốn phương án với hai phương án "nghe hợp lý" (như câu mẫu 1, 2, 3, 7, 12) · 5 nhiều ràng buộc: giảm latency mà vẫn giữ độ tin cậy (câu mẫu 9), tính tần suất nộp batch để đảm bảo SLA 30 giờ khi batch xử lý tới 24 giờ, hoặc kết hợp hai task statement trong một tình huống · 6 trace nhiều bước của một agent / pipeline có lỗi chồng nhau (vd hook thiếu, description tool mơ hồ và tool result làm phình context), hoặc câu chọn nhiều phải loại từng phương án.
- **Ngôn ngữ**: theo `languages.quiz` của người học (`learner.json`). Khác `en` → mock 3–4 và full: khoảng 30% câu tiếng Anh theo văn phong mục 7 Exam Guide (câu mở bằng triệu chứng có số liệu, bốn phương án mỗi cái một mệnh đề đầy đủ).

## Lịch và mock

- Thời lượng gợi ý khoảng 4 tuần nếu đã học CCDV-F / CCDV-P (phần lớn nội dung trùng); chưa học thì dài hơn. Lịch dựng bằng `/khoa batdau ccar-f` (hoặc `/tiendo ccar-f replan`), tính tổng phút của mọi khóa cùng ngày theo quỹ và trần trong `learner.json`.
- Gợi ý khi lập lịch (chốt khi replan): tuần đầu chấm tự đánh giá (`notes/self-assessment.md`) và làm 12 câu mẫu để thấy khoảng trống, dành nhiều buổi cho các mảng "nhấn mạnh riêng của CCAR-F"; ôn trộn `Tổng hợp` ở tuần cuối.
- Mock 20 câu (40 phút) `mock-1` … `mock-4` (độ khó 1–4); full mock 60 câu `full-1`, **120 phút (đúng thời lượng đề thật)**, nên xếp vào ngày cuối tuần hoặc ngày lễ (trần replan cuối tuần trong `learner.json`).
- Target tăng dần hướng tới `target_mock_pct` = 80: mock-1 55% · mock-2 62% · mock-3 68% · mock-4 72% · full-1 75% (đề xuất, chốt khi replan; mock cuối nên đạt ≥ 80% trước ngày thi).
- Ngưỡng sẵn sàng (`pass_score_pct` = 72): < 65% chưa sẵn sàng · 65–71% sát ngưỡng · 72–81% khá · ≥ 82% sẵn sàng.
- Trước ngày thi 2 tuần: đăng ký Pearson (chốt `exam_date`), tải lại Exam Guide kiểm tra version mới, kiểm tra ngôn ngữ đề và điều kiện dự thi.

<!-- skilljar:start -->

## Tài liệu Skilljar (prep course)

> Sinh tự động từ `.claude/skills/skilljar/paths.json` bằng `python scripts/skilljar_index.py`, đừng sửa tay. Trạng thái đã đọc và link note xem ở trang web của khóa (`notes/html/skilljar.html`). Tên EN ghi "(suy ra)" là đặt theo slug URL, chưa đối chiếu tiêu đề chính thức.

**Path `arf`:** [CCAR-F prep courses (日本語) — 7 course Anthropic Academy dùng chung](https://anthropic-partners.skilljar.com/page/claude-certified-architect-foundations-prep-courses-japanese) · bản EN: <https://anthropic-partners.skilljar.com/page/claude-certified-architect-foundations-prep-courses>

| # | Tên tiếng Anh | Tên tiếng Nhật | Link | Quy mô |
|---|---|---|---|---|
| 1 | AI Fluency: Framework & Foundations | AI 活用力：フレームワーク&基礎 | [JA](https://anthropic-partners.skilljar.com/ai-fluency-framework-foundations-japanese) · [EN](https://anthropic-partners.skilljar.com/ai-fluency-framework-foundations) | 16 bài |
| 2 | Building with the Claude API | Claude APIを使った構築 | [JA](https://anthropic-partners.skilljar.com/building-with-the-claude-api-japanese) · [EN](https://anthropic-partners.skilljar.com/claude-with-the-anthropic-api) | 75 bài |
| 3 | Claude on Google Cloud | Google CloudのVertex AIを使用したClaude | [JA](https://anthropic-partners.skilljar.com/claude-on-google-cloud-japanese) · [EN](https://anthropic-partners.skilljar.com/claude-with-google-vertex) | 75 bài |
| 4 | Claude Code in Action | Claude Codeを実践する | [JA](https://anthropic-partners.skilljar.com/claude-code-in-action-japanese) · [EN](https://anthropic-partners.skilljar.com/claude-code-in-action) | 10 bài |
| 5 | Claude 101 | Claude 101（日本語） | [JA](https://anthropic-partners.skilljar.com/claude-101-japanese) · [EN](https://anthropic-partners.skilljar.com/claude-101) | 15 bài |
| 6 | Claude with Amazon Bedrock | Amazon BedrockでのClaude | [JA](https://anthropic-partners.skilljar.com/claude-with-amazon-bedrock-japanese) · [EN](https://anthropic-partners.skilljar.com/claude-in-amazon-bedrock) | 73 bài |
| 7 | Introduction to Model Context Protocol | Model Context Protocol入門 | [JA](https://anthropic-partners.skilljar.com/introduction-to-model-context-protocol-japanese) · [EN](https://anthropic-partners.skilljar.com/introduction-to-model-context-protocol) | 11 màn |

<!-- skilljar:end -->
