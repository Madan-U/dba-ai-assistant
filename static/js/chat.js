/**
 * DBA AI Assistant — Chat Interface
 * Handles messaging, AI tool calls, session management
 */

const API = '/api';

let sessionId   = genSessionId();
let msgCount    = 0;
let toolCount   = 0;
let isTyping    = false;
let currentUser = null;

/* ============================================================
   INIT
   ============================================================ */
document.addEventListener('DOMContentLoaded', () => {
  const token = localStorage.getItem('token');
  if (!token) { window.location.href = '/'; return; }

  loadUser();
  bindEvents();
  autoResizeTextarea();
});

function loadUser() {
  try {
    const u = JSON.parse(localStorage.getItem('user') || '{}');
    currentUser = u;
    if (u.username) {
      document.getElementById('userAvatar').textContent = initials(u.username);
      document.getElementById('userName').textContent   = u.full_name || u.username;
      document.getElementById('userRole').textContent   = u.role === 'admin' ? 'Administrator' : 'Database Analyst';
    }
  } catch (e) { console.warn('User info error', e); }
}

function bindEvents() {
  document.getElementById('msgInput').addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submitMessage(); }
  });
  document.getElementById('sendBtn').addEventListener('click', submitMessage);
}

function autoResizeTextarea() {
  const ta = document.getElementById('msgInput');
  ta.addEventListener('input', () => {
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 160) + 'px';
  });
}

/* ============================================================
   SEND / RECEIVE
   ============================================================ */
async function submitMessage() {
  const ta  = document.getElementById('msgInput');
  const msg = ta.value.trim();
  if (!msg || isTyping) return;

  ta.value = '';
  ta.style.height = 'auto';

  await sendMessage(msg);
}

function quickSend(text) {
  if (isTyping) return;
  document.getElementById('msgInput').value = '';
  sendMessage(text);
}

async function sendMessage(text) {
  if (!text || isTyping) return;

  // Hide welcome banner after first message
  const banner = document.getElementById('welcomeBanner');
  if (banner) banner.style.display = 'none';

  appendUserMsg(text);
  msgCount++;
  updateStats();
  setLoading(true);

  // Show typing indicator
  const typingId = appendTyping();

  try {
    const token = localStorage.getItem('token');
    const res = await fetch(`${API}/chat/message`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
      body: JSON.stringify({ message: text, session_id: sessionId, include_history: false })
    });

    removeTyping(typingId);

    const data = await res.json();

    if (res.ok && data.success) {
      toolCount += (data.tools_called || []).length;
      updateStats();
      appendAIMsg(data.response, data.tools_called, data.execution_time_ms, data.tokens_used);
    } else {
      appendError(data.error || 'Failed to process your message. Please try again.');
    }
  } catch (err) {
    removeTyping(typingId);
    appendError('Network error — please check your connection.');
    console.error('Send error:', err);
  } finally {
    setLoading(false);
  }
}

/* ============================================================
   MESSAGE RENDERING
   ============================================================ */
function appendUserMsg(text) {
  const time = nowTime();
  const html = `
    <div class="msg msg-user" id="msg-${Date.now()}">
      <div class="msg-avatar">${initials(currentUser?.username || 'U')}</div>
      <div class="msg-body">
        <div class="msg-name">
          ${esc(currentUser?.username || 'You')}
          <span class="msg-time">${time}</span>
        </div>
        <div class="msg-bubble">${formatText(text)}</div>
      </div>
    </div>`;
  inject(html);
}

function appendAIMsg(text, tools = [], execMs, tokens) {
  const time  = nowTime();
  const thtml = tools.length
    ? `<div class="msg-tools">
         ${tools.map(t => `<span class="tool-pill">
           <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
             <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>
           </svg>
           ${esc(t)}
         </span>`).join('')}
       </div>`
    : '';

  const metaHtml = (execMs || tokens)
    ? `<div class="msg-meta-row">
         ${execMs ? `<span>⏱ ${execMs}ms</span>` : ''}
         ${tokens  ? `<span>🎫 ${tokens} tokens</span>` : ''}
       </div>`
    : '';

  const html = `
    <div class="msg msg-ai" id="msg-${Date.now()}">
      <div class="msg-avatar">AI</div>
      <div class="msg-body">
        <div class="msg-name">
          DBA Assistant
          <span class="msg-time">${time}</span>
        </div>
        <div class="msg-bubble">${formatText(text)}</div>
        ${thtml}
        ${metaHtml}
      </div>
    </div>`;
  inject(html);
}

function appendError(msg) {
  const html = `
    <div class="msg msg-ai" id="msg-${Date.now()}">
      <div class="msg-avatar">AI</div>
      <div class="msg-body">
        <div class="msg-name">DBA Assistant</div>
        <div class="msg-bubble" style="border-color:rgba(244,63,94,.3);background:rgba(244,63,94,.08);">
          <span style="color:#fb7185;">⚠</span> &nbsp;${esc(msg)}
        </div>
      </div>
    </div>`;
  inject(html);
}

function appendTyping() {
  const id = `typing-${Date.now()}`;
  const html = `
    <div class="msg msg-ai" id="${id}">
      <div class="msg-avatar">AI</div>
      <div class="msg-body">
        <div class="msg-name">DBA Assistant</div>
        <div class="typing-indicator">
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
        </div>
      </div>
    </div>`;
  inject(html);
  return id;
}

function removeTyping(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

/* ============================================================
   HELPERS
   ============================================================ */
function inject(html) {
  const container = document.getElementById('chatMessages');
  container.insertAdjacentHTML('beforeend', html);
  container.scrollTo({ top: container.scrollHeight, behavior: 'smooth' });
}

function formatText(raw) {
  if (!raw) return '';
  let s = raw
    .replace(/&/g,'&amp;')
    .replace(/</g,'&lt;')
    .replace(/>/g,'&gt;');

  // Code blocks
  s = s.replace(/```[\w]*\n?([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
  // Inline code
  s = s.replace(/`([^`\n]+)`/g, '<code>$1</code>');
  // Bold
  s = s.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  // Italic
  s = s.replace(/\*(.+?)\*/g, '<em>$1</em>');
  // Headers
  s = s.replace(/^#{3}\s(.+)$/gm, '<h3 style="font-size:.9rem;font-weight:700;color:var(--text);margin:12px 0 6px;">$1</h3>');
  s = s.replace(/^#{2}\s(.+)$/gm, '<h2 style="font-size:1rem;font-weight:700;color:var(--text);margin:14px 0 6px;">$1</h2>');
  s = s.replace(/^#{1}\s(.+)$/gm, '<h1 style="font-size:1.1rem;font-weight:700;color:var(--text);margin:14px 0 6px;">$1</h1>');
  // Bullets
  s = s.replace(/^\s*[-*]\s+(.+)$/gm, '<li style="margin-left:18px;margin-bottom:4px;">$1</li>');
  s = s.replace(/(<li[^>]*>.*<\/li>)/gs, '<ul style="margin:8px 0;padding:0;">$1</ul>');
  // Newlines
  s = s.replace(/\n/g, '<br>');

  return s;
}

function esc(s) {
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function initials(name = '') {
  const parts = name.split(/[\s_@.]+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return name.substring(0, 2).toUpperCase() || 'U';
}

function nowTime() {
  return new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
}

function genSessionId() {
  return 'sess_' + Date.now() + '_' + Math.random().toString(36).slice(2, 9);
}

function updateStats() {
  document.getElementById('msgCount').textContent = msgCount;
  document.getElementById('toolCount').textContent = toolCount;
}

function setLoading(active) {
  isTyping = active;
  const btn      = document.getElementById('sendBtn');
  const icon     = document.getElementById('sendIcon');
  const spinner  = document.getElementById('sendSpinner');
  const textarea = document.getElementById('msgInput');

  btn.disabled      = active;
  textarea.disabled = active;
  icon.classList.toggle('hidden', active);
  spinner.classList.toggle('hidden', !active);
}

/* ============================================================
   SESSION / AUTH
   ============================================================ */
function newSession() {
  if (isTyping) return;
  if (!confirm('Start a new conversation? Current session will be cleared.')) return;

  // Clear messages except welcome banner
  const container = document.getElementById('chatMessages');
  const msgs = container.querySelectorAll('.msg');
  msgs.forEach(m => m.remove());

  // Restore welcome banner
  const banner = document.getElementById('welcomeBanner');
  if (banner) banner.style.display = '';
  else {
    // Re-inject if it was removed
    const welcomeHTML = `
    <div class="welcome-banner" id="welcomeBanner">
      <div class="welcome-icon">🧠</div>
      <div class="welcome-content">
        <h3>Welcome to your DBA AI Assistant</h3>
        <p>I have direct access to your SQL Server inventory. Ask me anything — I'll query the database and give you precise, real-time answers.</p>
        <div class="welcome-tags" id="welcomeTags">
          <button class="welcome-tag" onclick="quickSend('Show all production SQL servers')">📊 All Production Servers</button>
          <button class="welcome-tag" onclick="quickSend('List critical priority instances')">🚨 Critical Instances</button>
          <button class="welcome-tag" onclick="quickSend('Get inventory summary with counts')">📈 Inventory Overview</button>
          <button class="welcome-tag" onclick="quickSend('Show servers with AlwaysOn enabled')">🔄 AlwaysOn Servers</button>
        </div>
      </div>
    </div>`;
    container.insertAdjacentHTML('afterbegin', welcomeHTML);
  }

  sessionId = genSessionId();
  msgCount  = 0;
  toolCount = 0;
  updateStats();
  document.getElementById('msgInput').focus();
}

function logout() {
  if (!confirm('Are you sure you want to sign out?')) return;
  localStorage.removeItem('token');
  localStorage.removeItem('user');
  window.location.href = '/';
}
