# Khóa CCDV-P · Claude Certified Developer – Professional

Quy tắc riêng của khóa này. Quy tắc chung (người học, lệnh, cách hiển thị đề, cấu trúc dữ liệu) nằm ở `CLAUDE.md` gốc. Mọi đường dẫn dưới đây tính từ thư mục khóa `courses/ccdv-p/`.

- Exam Guide chính thức (v1.0, hiệu lực từ 11/2026, xác minh 2026-11-30): `exam-guide.md`, PDF gốc trên Skilljar: <https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794947325/Claude_Certified_Developer-Professional_Exam_Guide.pdf> (`course.json` → `exam_guide_url`). Đây là nguồn sự thật về phạm vi đề, trọng số và mục tiêu.
- Domain, chủ đề chuẩn: `course.json`. Ngày bắt đầu, ngày thi: `learner.json` → `courses.ccdv-p` (cá nhân).
- Phạm vi **CCDV-F** (Developer – Foundations) được coi là kiến thức đã biết. Nên học khóa `ccdv-f` trước, rồi học CCDV-P khoảng 6 tuần.
- Mục tiêu: đậu lần đầu, mock ≥ 80%.

## Thông tin đề thi

- 70 câu (60 tính điểm, 10 không tính), 120 phút.
- Câu hỏi dạng tình huống, chọn 1 hoặc chọn nhiều.
- Đậu ở scaled 720/1000; dự án quy đổi gần đúng thành 72% để so điểm luyện tập.
- Đề kiểm tra **nguyên tắc vận hành production** (phân loại lỗi, calibration, defense-in-depth, progressive rollout...), không kiểm tra tên beta header hay ngày phát hành.

## Domain và chủ đề chuẩn

| Mã | Domain | Trọng số | Chủ đề |
|---|---|---|---|
| **ARCH** | Advanced Agent Architecture and Orchestration | 17% | Multi-Agent Orchestration · Durable Execution & State · Architecture Selection · Context & Memory Architecture |
| **INTG** | Production Integration, Reliability, and Knowledge Grounding | 20% | Reliability Engineering · Scale & Throughput · Production MCP & Change Management · Retrieval & Knowledge Grounding |
| **OBS** | Observability and Production Monitoring | 12% | Telemetry & Instrumentation · Monitoring & Alerting · Trace Analysis |
| **DBG** | Advanced Debugging and Incident Response | 10% | Failure Diagnosis · Incident Response |
| **EVAL** | Evaluation Engineering and Quality Assurance | 12% | Evaluation System Design · LLM-as-Judge · Online Quality Measurement |
| **COST** | Cost and Latency Optimization at Scale | 8% | Cost Architecture · Latency Engineering |
| **SEC** | Runtime Guardrails and Production Security | 11% | Runtime Guardrails · Threat Defense · Identity, Secrets & Audit |
| **FLEET** | Agent Fleet Operations for Software Delivery | 10% | Parallel Agent Orchestration · AI Code Review Operations · Unattended Agent Operations · Org-wide Agent Configuration |
| FND | Kiến thức nền Developer – Foundations (không có trọng số) | 0% | Developer Foundations |

`Tổng hợp` trong schedule là ngày ôn trộn nhiều chủ đề; quiz ngày đó mặc định chuyển sang `weak`.

**Ngoài phạm vi** (guide không có danh sách loại trừ, dự án tự quy định): huấn luyện / fine-tune model, nội bộ kiến trúc model; giá và hạn mức cụ thể của một gói thương mại; chi tiết UI Console / claude.ai; quản trị tổ chức thuần túy không liên quan vận hành (billing, mời thành viên).

## Ghi chú cho `ccd-tutor`

- Điểm mạnh / yếu riêng của người học: `learner.md`. Mặc định coi người học chưa có nhiều kinh nghiệm SRE/observability và eval engineering ở quy mô lớn. Giải thích **vì sao** một pattern production đúng (failure mode nào nó chặn, trade-off), tập trung vào thứ dễ sai: phân loại lỗi, thứ tự ưu tiên, control tất định so với control dựa vào prompt, calibration, sai lầm khi đo lường.
- Mục "Kiến thức trọng tâm" chỉ ra skill nào trong `exam-guide.md` mục 5 mà nó phục vụ.
- Kiến thức FND chỉ dạy ở mức cần để hiểu tình huống Professional (phần đầy đủ thuộc khóa `ccdv-f`).
- Tính năng beta / mới hơn guide (11/2026): ghi "(beta)" hoặc "(mới — chưa chắc có trong đề)", thêm vào `notes/release-updates.md`, không dùng làm đáp án đúng trong phần bẫy.
- Tài liệu bên ngoài guide nêu tên: OWASP Top 10 for LLM Applications, NIST AI RMF + Generative AI Profile, OpenTelemetry GenAI semantic conventions.
- Ghi chú Skilljar (nếu người học đã đọc bằng `/skilljar`; dữ liệu cá nhân, không có trong repo): `notes/skilljar-ccdvp-*.md` (8 course của prep path). Ghi chú khóa Architect CCAR-P nằm ở `courses/ccar-p/notes/skilljar-ccar-p-m*.md` — chỉ tham khảo, không phải phạm vi đề CCDV-P.

## Quy tắc ra đề (`ccd-examiner`)

- Đọc `exam-guide.md` mục 5 và 7 trước khi ra mock/full/diagnostic; mỗi câu gắn được với một skill trong mục 5.
- **Mô phỏng câu mẫu mục 7**: tình huống production cụ thể, có bằng chứng (trace, metric, log, kết quả red-team). Câu hỏi luôn là "biện pháp nào tốt nhất / làm gì trước tiên / control nào đóng lỗ hổng trực tiếp nhất".
- **FND** chỉ ra trong `quiz`/`diagnostic` khi được giao. Mock và full không có câu FND thuần; kiến thức FND chỉ lồng trong tình huống Professional.
- Distractor dựa trên hiểu lầm có thật: retry mọi lỗi như nhau; tin prompt là ranh giới bảo mật; dùng judge chưa calibration để chặn release; đổi model to hơn để vá lỗi dữ liệu; log thay cho chặn; tăng `max_tokens` để chữa refusal; sửa system prompt giữa hội thoại làm vỡ cache; đo latency trung bình thay vì p95/TTFT; cho AI review chặn merge ngay mà không chạy shadow. Thêm dạng "làm nhiều hơn cùng một việc sai": tăng retry, đổi model to hơn, thêm câu vào prompt, chỉ log mà không chặn, hạ threshold.
- **Phân bổ câu** theo trọng số 17/20/12/10/12/8/11/10:
  - 20 câu: ARCH 3 · INTG 4 · OBS 3 · DBG 2 · EVAL 3 · COST 2 · SEC 2 · FLEET 1. Mock chẵn (2, 4, 6): ARCH 3 · INTG 4 · OBS 2 · DBG 2 · EVAL 2 · COST 2 · SEC 3 · FLEET 2 (bù trọng số qua các đề).
  - 60 câu: ARCH 10 · INTG 12 · OBS 7 · DBG 6 · EVAL 7 · COST 5 · SEC 7 · FLEET 6.
  - `diagnostic` (20 câu): thêm 2 câu FND, lấy bớt từ INTG và ARCH.
- **Thang độ khó** (ví dụ cho khóa này): 1 nhận ra nguyên tắc (429 thì backoff, không retry refusal) · 3 kết hợp 2 khái niệm, đọc trace/metric/config ngắn · 6 nhiều domain trong một tình huống, vd sự cố sau migration model kéo theo eval gate sai, cache miss, chi phí tăng và fallback vòng lặp.
- **Ngôn ngữ**: theo `languages.quiz` của người học (`learner.json`). Khác `en` → mock 5–6 và full: khoảng 30% câu tiếng Anh theo văn phong mục 7 Exam Guide (đề thật có thể chỉ có tiếng Anh). `en` → toàn bộ tiếng Anh.

## Lịch và mock

- Mock 20 câu (40 phút) `mock-1` … `mock-6` rải đều trong lịch, dày hơn ở 2 tuần cuối, độ khó tăng dần; full mock 60 câu (105 phút) `full-1`, `full-2` trong tuần cuối trước ngày thi.
- Ngưỡng sẵn sàng (`pass_score_pct` = 72): < 65% chưa sẵn sàng · 65–71% sát ngưỡng · 72–81% khá · ≥ 82% sẵn sàng.
- Trước ngày thi 2 tuần: nhắc tải lại Exam Guide PDF, kiểm tra version mới và ngôn ngữ đề khi đăng ký Pearson.

<!-- skilljar:start -->

## Tài liệu Skilljar (prep course)

> Sinh tự động từ `.claude/skills/skilljar/paths.json` bằng `python scripts/skilljar_index.py`, đừng sửa tay. Trạng thái đã đọc và link note xem ở trang web của khóa (`notes/html/skilljar.html`). Tên EN ghi "(suy ra)" là đặt theo slug URL, chưa đối chiếu tiêu đề chính thức.

**Path `p`:** [CCDV-P prep course (日本語) — 8 course = 8 domain](https://anthropic-partners.skilljar.com/path/claude-certified-developer-professional-prep-course-japanese)

| # | Tên tiếng Anh | Tên tiếng Nhật | Link | Quy mô |
|---|---|---|---|---|
| 1 | Production Integration, Reliability, and Knowledge Grounding (suy ra) | 本番環境での統合、信頼性、ナレッジグラウンディング | [JA](https://anthropic-partners.skilljar.com/production-integration-reliability-and-knowledge-grounding-japanese) | 2 màn |
| 2 | Advanced Agent Architecture and Orchestration (suy ra) | 高度なエージェントアーキテクチャとオーケストレーション | [JA](https://anthropic-partners.skilljar.com/advanced-agent-architecture-and-orchestration-japanese) | 12 màn |
| 3 | Observability and Production Monitoring (suy ra) | オブザーバビリティと本番環境のモニタリング | [JA](https://anthropic-partners.skilljar.com/observability-and-production-monitoring-japanese) | 3 màn |
| 4 | Evaluation Engineering and Quality Assurance (suy ra) | 評価エンジニアリングと品質保証 | [JA](https://anthropic-partners.skilljar.com/evaluation-engineering-and-quality-assurance-japanese) | 2 màn |
| 5 | Runtime Guardrails and Production Security (suy ra) | ランタイムガードレールと本番環境のセキュリティ | [JA](https://anthropic-partners.skilljar.com/runtime-guardrails-and-production-security-japanese) | 9 màn |
| 6 | Advanced Debugging and Incident Response (suy ra) | 高度なデバッグとインシデント対応 | [JA](https://anthropic-partners.skilljar.com/advanced-debugging-and-incident-response-japanese) | 4 màn |
| 7 | Agent Fleet Operations for Software Delivery (suy ra) | ソフトウェアデリバリーのためのエージェントフリート運用 | [JA](https://anthropic-partners.skilljar.com/agent-fleet-operations-for-software-delivery-japanese) | 8 màn |
| 8 | Cost and Latency Optimization at Scale (suy ra) | 大規模環境でのコストとレイテンシの最適化 | [JA](https://anthropic-partners.skilljar.com/cost-and-latency-optimization-at-scale-japanese) | 6 màn |

<!-- skilljar:end -->
