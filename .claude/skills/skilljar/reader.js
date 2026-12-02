// Helper đọc nội dung khóa Skilljar dạng SCORM (dán nguyên khối vào mcp__claude-in-chrome__javascript_tool).
// Nội dung nằm trong 2 lớp iframe CÙNG origin; mỗi màn là <section class="screen" id="S01|S10A|S19B|CERT…">.
// Chỉ đọc DOM text của section.screen. KHÔNG đọc <script>/mã hàm (bộ lọc riêng tư chặn — không tìm cách lách),
// KHÔNG gọi hàm của trang (*Submit, *retry, markComplete, scorm*).
// Kết quả trả về: danh sách màn "id · độ dài markdown · tiêu đề" (hoặc 'not loaded').
let __ok = false;
for (let i = 0; i < 25; i++) {
  const f = document.querySelector('iframe');
  const g = f && f.contentDocument && f.contentDocument.querySelector('iframe');
  if (g && g.contentDocument && g.contentDocument.querySelectorAll('section.screen').length) { __ok = true; break; }
  await new Promise(r => setTimeout(r, 1000));
}
window.__doc = () => document.querySelector('iframe').contentDocument.querySelector('iframe').contentDocument;
// Markdown gọn của một màn: heading, list, bảng (| a | b |), bỏ script/style/svg.
window.__md = (id) => {
  const root = __doc().getElementById(id);
  if (!root) return '(không có màn ' + id + ')';
  const out = [];
  const walk = (n) => {
    for (const c of n.childNodes) {
      if (c.nodeType === 3) { const t = c.textContent.replace(/\s+/g, ' '); if (t.trim()) out.push(t); continue; }
      if (c.nodeType !== 1) continue;
      const tag = c.tagName;
      if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'svg') continue;
      if (tag === 'TR') { out.push('\n| ' + [...c.children].map(x => x.textContent.replace(/\s+/g, ' ').trim()).join(' | ') + ' |'); continue; }
      if (/^H[1-6]$/.test(tag)) { out.push('\n' + '#'.repeat(+tag[1]) + ' ' + c.textContent.replace(/\s+/g, ' ').trim() + '\n'); continue; }
      if (tag === 'LI') out.push('\n- ');
      if (['P', 'DIV', 'SECTION', 'TABLE', 'UL', 'OL', 'BR', 'FIGURE', 'LABEL', 'BUTTON', 'PRE'].includes(tag)) out.push('\n');
      walk(c);
    }
  };
  walk(root);
  return out.join('').replace(/\n\s*\n+/g, '\n').trim();
};
// Code trong ô nhập / <pre> (bài sửa code thường để ở đây).
window.__code = (id) => [...__doc().getElementById(id).querySelectorAll('pre, code, textarea')].map(e => e.value || e.textContent).join('\n---\n');
window.__list = () => [...__doc().querySelectorAll('section.screen')]
  .map(s => s.id + ' · ' + __md(s.id).length + ' · ' + s.textContent.replace(/\s+/g, ' ').trim().slice(0, 30)).join('\n');
__ok ? __list() : 'not loaded: ' + location.pathname
