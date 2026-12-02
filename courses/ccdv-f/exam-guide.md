# Claude Certified Developer – Foundations · Exam Guide

> Bản chép từ PDF chính thức **Version 1.1, hiệu lực từ 2026-12-07** (Claude Certification Program), bản gốc: [trang Partner Certifications trên Skilljar](https://anthropic-partners.skilljar.com/page/partner-certifications) (mục Exam Guide). Tra ngày 2026-11-30.
> Bản tiếng Nhật chính thức: trên Skilljar ([Partner Certifications](https://anthropic-partners.skilljar.com/page/partner-certifications)) (trang [Partner Certifications](https://anthropic-partners.skilljar.com/page/partner-certifications), xác minh 2026-11-30: thi tiếng Anh/tiếng Nhật, phí $125 USD).
> Mục 1–3 tóm tắt tiếng Việt; mục 4–7 giữ nguyên tiếng Anh. Mục 9–14 (đăng ký, quy định) chỉ tóm tắt.
> ⚠️ Bản v1.0 (07/2026) và v1.1 bản 11/2026 (thi tới 06/12) có blueprint khác: 53 câu, trọng số khác. Thi từ 07/12/2026 dùng bản này.

## 1–3. Chứng chỉ này dành cho ai (tóm tắt)

- Xác nhận khả năng **xây dựng và đưa vào sử dụng** ứng dụng, agent, workflow dùng Claude ở chất lượng production: tích hợp qua Messages API và SDK, xây agent và workflow bằng Claude Agent SDK, dùng Claude Code để hiện đại hóa và mở rộng codebase; prompt và context engineering, custom tool và MCP server, chọn model và quản lý token cho cost và latency, eval và debug failure mode, secure-by-design.
- Đối tượng: software engineer, AI/ML engineer, full-stack/backend developer, solutions engineer. Thường có 1–5 năm kinh nghiệm phần mềm và ≥ 6 tháng làm thực tế với Claude; thành thạo Python và/hoặc TypeScript, REST, JSON, CLI; hiểu LLM, agent, context management, MCP. Làm việc với Messages API, Agent SDK, Managed Agents, Claude Code (CLI, desktop, IDE, web, mobile), MCP, Git/GitHub Actions, môi trường doanh nghiệp có chính sách IT chặt.

Năng lực được đánh giá (nguyên văn mục 2):

- Choosing between workflow and agentic architectures, and building Claude Agent SDK agents, harnesses, and hooks that enforce required actions
- Integrating Claude through the Messages API and SDKs, including tool use, streaming, structured output, prompt caching, batch processing, and resilient error handling
- Operating and extending Claude Code, including configuration precedence, permission modes, Skills, plugins, hooks, and subagents
- Building evaluations, including calibrated LLM-as-judge harnesses and golden sets, and diagnosing failure modes from traces
- Selecting model tiers and thinking options, and optimizing cost and latency through caching, batching, and token budgets
- Engineering prompts and context to control behavior, prevent drift, harden output parsing, and ground answers in supplied documents
- Defending against prompt injection with layered, deterministic guardrails, least privilege, and correct credential handling
- Building custom tools and MCP servers, and choosing the right mechanism among built-in tools, custom tools, Skills, and MCP

## 4. Exam Details at a Glance

| | |
|---|---|
| Credential | Claude Certified Developer – Foundations |
| Exam code | CCDV-F |
| Number of items | 70, of which 60 are scored and 10 are unscored items. Unscored items are not identified and do not affect your score. |
| Item format | Scenario-based multiple-choice items; each item states how many responses to select |
| Time limit | 120 minutes |
| Delivery | Proctored: online proctored and/or test center, per program policy |
| Prerequisites | None. The credential is awarded based on exam performance alone. |
| Passing score | Scaled score of 720 on a scale of 100–1,000 |
| Exam fee | $125 USD |
| Validity period | 12 months from the date the credential is awarded |
| Result reporting | Pass/fail with scaled score (100–1,000), plus percent-correct by domain on the score report |

## 5. Exam Content Outline (Blueprint)

| Domain | Content Domain | Weight | Mã trong dự án |
|---|---|---|---|
| 1 | Agents and Workflows | 17% | AGENT |
| 2 | Applications and Integration | 20% | APP |
| 3 | Claude Code | 8% | CC |
| 4 | Eval, Testing, and Debugging | 10% | EVAL |
| 5 | Model Selection and Optimization | 12% | MODEL |
| 6 | Prompt and Context Engineering | 15% | PROMPT |
| 7 | Security and Safety | 8% | SEC |
| 8 | Tools and MCP | 10% | TOOL |

### Domain 1: Agents and Workflows (17%)

**Architecture and Runtime Selection** — Evaluating whether a workflow or an agentic architecture fits a set of business requirements, error tolerance, and audit constraints. This includes choosing the orchestrator and subagent decomposition and selecting the execution environment: a self-hosted harness or a managed, sandboxed agent runtime.

**Agent SDK Construction and Hooks** — Building and correcting Claude Agent SDK agent definitions, custom agent loops and harnesses, and hook configurations so that required actions execute deterministically rather than at the model's discretion.

**Agent Pattern Diagnosis** — Analyzing a trace or description of a misbehaving agent to identify which design pattern is missing or misapplied, such as tool-use loop termination, subagent isolation, memory, or context-window management, and selecting the pattern that corrects the behavior.

### Domain 2: Applications and Integration (20%)

**Messages API Mechanics** — Applying Messages API mechanics in application code and API requests, including message structure, tool use, streaming, vision, thinking, prompt caching, structured output, and stop reasons, to produce the intended behavior, and choosing between realtime and batch processing.

**Application Boundary and Surface Behavior** — Evaluating an application design for how Claude interprets instructions on different surfaces, what content crosses the application boundary, and whether its schema and session decisions meet the stated requirements.

**Configuration and SDLC Integration** — Determining the correct configuration for a Claude system from its configuration artifacts and SDLC context, including CLAUDE.md files, settings.json, model version pinning, prompt versioning, plugin dependencies, and CI integration, and assessing how a configuration change affects each environment.

**Integration Resilience** — Analyzing failing or degraded integration code and its error output to find the defect and select a correction consistent with documented API error semantics. Defects include mishandled streaming events and terminal-event semantics, retry and fallback logic that does not distinguish Anthropic's error classes (rate limits, overloaded, invalid request, timeout), and faulty multi-format ingestion through the Files API.

### Domain 3: Claude Code (8%)

**Claude Code Operation** — Operating Claude Code correctly across the CLI, desktop, IDE, web, and mobile surfaces, including session management, the CLAUDE.md hierarchy and precedence, settings.json, permission modes, headless and streaming modes, and built-in commands.

**Claude Code Customization and Extension** — Analyzing a repeatable team workflow to choose the extension mechanism that fits it, whether a Skill, plugin, Rules file, hook, subagent, or slash command, and authoring and packaging that extension for distribution.

### Domain 4: Eval, Testing, and Debugging (10%)

**Evaluation Design** — Constructing an evaluation that measures a stated quality goal for a Claude application or component, including LLM-as-judge harnesses calibrated against human-labeled data, golden sets, regression tests, and behavioral checks, and selecting defensible metrics.

**Failure-Mode Diagnosis** — Analyzing a trace excerpt or reproduction to identify the failure mode, such as hallucination, refusal, under-acting, context loss, format drift, or inconsistent output; isolating whether it originates in the integration layer or in model output; and selecting a recovery that addresses the cause rather than the symptom.

### Domain 5: Model Selection and Optimization (12%)

**Generation Mechanics and Model Options** — Applying an understanding of tokens, context windows, sampling and non-determinism, and model options such as adaptive thinking and effort levels to predict, explain, and control an observed behavior.

**Model Tier Selection and Release Planning** — Evaluating model tier options across quality, latency, and cost against task requirements and binding constraints, justifying the selection, and planning for behavior change across model releases using regression evaluations.

**Cost Diagnosis and Optimization** — Analyzing usage or cost data to identify the dominant cost driver, selecting the optimization that addresses it, such as prompt caching (single, layered, and rolling breakpoints and checkpoint placement), batch processing, or token budgets, and quantifying the expected impact.

### Domain 6: Prompt and Context Engineering (15%)

**Context Management for Long-Running Sessions** — Analyzing context bloat or drift in a long-running session or agent and selecting the management technique that restores intended behavior, such as compaction, tool-output pruning, subagent isolation, or criteria for starting a fresh session.

**Prompt Revision** — Revising a prompt to close a gap between intended and actual output that regression evaluations have exposed, using instruction clarity, system-versus-user placement, zero-, single-, or multi-shot examples, output constraints, and input sanitization, closing the gap and keeping it closed.

**Structured Output and Defensive Parsing** — Applying structured outputs with strict schema validation, response validation, and defensive parsing of free-text fallbacks to protect downstream code from malformed or unexpected model output.

**Grounding and Source Citation** — Constructing a request that grounds answers in the supplied documents, cites their source, and returns 'not found' when the documents do not contain the answer. This includes deciding, based on corpus size, cost, and freshness, whether to supply the full document set in context or retrieve only the relevant passages.

### Domain 7: Security and Safety (8%)

**Prompt Injection and Jailbreak Defense** — Analyzing the prompt-injection and jailbreak exposure of an agent that processes untrusted content, and selecting layered mitigations that prevent data leakage and unintended actions without breaking the agent's function.

**Deterministic Guardrails and Least Privilege** — Applying guardrail layering, least privilege, and hooks as deterministic enforcement so that destructive actions cannot execute even under adversarial instruction.

**API Key and Credential Handling** — Handling Anthropic API keys and credentials correctly in development and production, including server-side proxying rather than client embedding, workspace-scoped keys versus admin keys, environment separation, rotation, and access monitoring, without exposing any key beyond its intended scope.

### Domain 8: Tools and MCP (10%)

**Tool Design and Response Shaping** — Implementing a tool for an integration need: a function schema, a description that drives correct invocation, response shaping so the model receives a minimal and actionable result, error handling, the choice of execution side, and an approval pattern, and assembling the tool set for performance.

**MCP Server Development and Integration** — Building, deploying, and integrating an MCP server into Claude applications and workflows, including its resources, tools, and prompts, the choice of transport (stdio or HTTP), and authentication.

**Capability Mechanism Selection** — Evaluating built-in tools, custom tools, Skills, and MCP servers for a use case, based on where the capability must live, who maintains it, and how Claude discovers and invokes it, and justifying the selection.

## 6. How to Prepare

- Study the exam blueprint in Section 5 and self-assess against each objective
- Review official Anthropic documentation and engineering guidance for the Claude Developer Platform (Messages API, Claude Agent SDK, and Claude Managed Agents), Claude Code (including Skills, plugins, Rules files, hooks, and subagents), and MCP, as well as the differences between first-party API and cloud-platform deployments
- Build and ship at least one tool-using Claude agent or workflow, with the Claude Agent SDK or a custom harness, that includes custom tools or an MCP server, structured outputs, prompt caching, an evaluation run against a golden set, and deterministic guardrails
- Practice the Foundations competencies: deciding between workflow and agentic architectures, reading and writing correct Messages API interactions, diagnosing integration and agent failures from traces and error output, calibrating an LLM-as-judge evaluator against human labels, placing prompt-cache breakpoints, revising a failing prompt, grounding answers in supplied documents, and selecting the right capability mechanism among tools, Skills, and MCP
- Complete the sample questions in Section 7 to familiarize yourself with item style

## 7. Sample Questions

**Sample 1 — Domain 2, Applications and Integration.** A developer integrates a streaming Messages API call into a customer-support web application. Users report that long answers sometimes end mid-sentence with no error shown. The handler appends the text from each `content_block_delta` event to the page and treats the first `content_block_stop` event as the end of the response; it never reads the stop reason. Which change most directly fixes the defect?

- A. Increase the maximum output tokens so that long answers are less likely to be cut off by the output limit before they finish.
- B. Treat `message_stop` as the terminal event and read the stop reason from `message_delta`, so that a response stopped at the output limit is flagged rather than shown as complete.
- C. Switch to a non-streaming request so that the full response arrives in a single payload once generation has finished.
- D. Retry the request with exponential backoff whenever a response arrives shorter than the length expected for the question.

**Sample 2 — Domain 5, Model Selection and Optimization.** A document-review service sends every request with the same system prompt and tool definitions (several thousand tokens), followed by a per-customer policy document that changes a few times a day, followed by the user's question. The team enabled prompt caching by placing a single cache breakpoint after the user's question. Usage data shows almost no cache reads, and input tokens remain the dominant cost. Which change produces the largest cost reduction without changing the model's behavior?

- A. Extend the cache lifetime on the existing breakpoint so that cached entries survive longer between one request and the next from the same customer.
- B. Place one breakpoint after the system prompt and tool definitions and a second after the policy document, so each prefix is reused on its own schedule.
- C. Switch the review step to a smaller model tier so that the same input tokens are billed at a lower per-token rate.
- D. Shorten the system prompt and tool descriptions so that fewer input tokens are sent on each request, cached or not.

**Sample 3 — Domain 8, Tools and MCP.** An order-support agent has a tool, `get_order_status`, with a single required parameter, `order_id` (string). Traces show that the model frequently calls the tool with the customer's name instead of the order identifier, receives an error, and then tells the customer that the order cannot be found. The tool description reads "Looks up an order." Which revision most reliably corrects the behavior?

- A. Add a system prompt instruction telling the model to always use identifiers rather than names when it calls any tool, and to apologize to the customer whenever a lookup fails.
- B. Rewrite the description to state that `order_id` is the alphanumeric order identifier, not a name, with an example, and to ask for it when missing; return a structured error naming the expected format.
- C. Set `tool_choice` to force the tool to be called on every turn so that the model cannot skip the lookup or answer the customer from memory.
- D. Add a second tool, `get_order_status_by_name`, so that whichever value the model supplies, a name or an identifier, the lookup succeeds and returns the order.

<details><summary>Answer key and rationale</summary>

- **Sample 1: B.** `content_block_stop` closes a single content block, not the message; a response that contains more than one block is cut off after the first, and because the stop reason in `message_delta` is never read, a response that stopped at the output limit is presented as a complete answer. `message_stop` is the terminal event. Raising the output limit (A) reduces how often truncation occurs but does not detect it; abandoning streaming (C) hides the defect at the cost of the streaming experience; retrying (D) treats a deterministic stop condition as a transient failure.
- **Sample 2: B.** Prompt caching matches on an exact prefix up to a breakpoint. A breakpoint placed after the user's question makes every request's prefix unique, so nothing is ever reused. Layering breakpoints by change cadence lets the static prefix be reused across every customer and the policy prefix across each customer's questions, with no change to what the model sees. A longer cache lifetime (A) cannot help entries that are never matched; a smaller tier (C) changes behavior and quality; trimming the prompt (D) yields a small saving and risks changing behavior.
- **Sample 3: B.** The tool description and schema are what the model reads when deciding how to call a tool, so the fix belongs there; instructing the model to ask for the identifier closes the error path, and a structured error with the expected format lets the model recover. A general system-prompt instruction (A) is weaker than guidance attached to the tool itself; forcing the tool call (C) does not change the argument the model supplies; a lookup by name (D) expands the tool surface, can return another customer's order on an ambiguous name, and masks the missing-identifier case.

</details>

## 8–14. Chấm điểm, đăng ký, quy định (tóm tắt)

- Criterion-referenced: đậu ở **scaled 720/1000**; báo cáo có % đúng theo domain (không dùng để xét đậu). 10 câu không tính điểm trộn lẫn, không được đánh dấu.
- Đăng ký qua **Anthropic Partner Academy → Pearson VUE** (OnVUE online hoặc test center). Hủy / dời: OnVUE tới 1 giờ trước, test center 48 giờ trước. Giá đã gồm chiết khấu partner nếu có.
- Thi lại: chờ 14 / 30 / 90 ngày sau lần trượt 1 / 2 / 3; tối đa 4 lần trong 12 tháng; mỗi lần đều mất phí.
- Hiệu lực 12 tháng. Gia hạn đúng hạn: bài đánh giá miễn phí, không giám sát trên Partner Academy; hết hạn thì thi lại toàn bộ.
- Giấy tờ: ID có ảnh còn hạn, tên khớp chính xác với hồ sơ (chỉ tự sửa được một lần).
- Chưa thấy thông tin về ngôn ngữ đề (tiếng Nhật) trong guide → kiểm tra khi đăng ký Pearson.

## Ghi chú cho dự án

- Mã domain và chủ đề chuẩn (24 skill) ở `course.json`; bảng và quy tắc riêng ở `COURSE.md`.
- Phạm vi CCDV-F là kiến thức nền của CCDV-P (`courses/ccdv-p`).
