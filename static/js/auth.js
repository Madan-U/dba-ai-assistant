/**
 * DBA AI Assistant — Authentication
 */

const API = '/api';

/* ---- Redirect if already logged in ---- */
document.addEventListener('DOMContentLoaded', async () => {
  const token = localStorage.getItem('token');
  if (token && await validateToken(token)) {
    window.location.href = '/chat';
  }
});

/* ---- Login form ---- */
document.getElementById('loginForm').addEventListener('submit', async e => {
  e.preventDefault();
  clearAlert();

  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value;

  if (!username || !password) {
    showAlert('Please enter both username and password.', 'error');
    return;
  }

  setBusy(true);

  try {
    const res  = await fetch(`${API}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });

    const data = await res.json();

    if (res.ok && data.success) {
      localStorage.setItem('token', data.token);
      localStorage.setItem('user', JSON.stringify(data.user));
      showAlert('Login successful! Redirecting…', 'success');
      setTimeout(() => { window.location.href = '/chat'; }, 900);
    } else {
      showAlert(data.error || 'Invalid credentials. Please try again.', 'error');
      setBusy(false);
    }
  } catch (err) {
    showAlert('Network error — please check your connection.', 'error');
    setBusy(false);
    console.error('Login error:', err);
  }
});

/* ---- Helpers ---- */
async function validateToken(token) {
  try {
    const res = await fetch(`${API}/auth/validate`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    const data = await res.json();
    return res.ok && data.valid;
  } catch { return false; }
}

function setBusy(busy) {
  const btn     = document.getElementById('loginBtn');
  const text    = document.getElementById('loginBtnText');
  const spinner = document.getElementById('loginBtnSpinner');
  const icon    = document.getElementById('loginBtnIcon');
  const inputs  = document.querySelectorAll('.form-input');

  btn.disabled = busy;
  text.classList.toggle('hidden', busy);
  spinner.classList.toggle('hidden', !busy);
  if (icon) icon.classList.toggle('hidden', busy);
  inputs.forEach(i => i.disabled = busy);
}

function showAlert(msg, type = 'info') {
  const c = document.getElementById('alertContainer');
  const cls = type === 'error' ? 'alert-error'
            : type === 'success' ? 'alert-success'
            : 'alert-info';

  const icon = type === 'error' ? `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`
             : type === 'success' ? `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`
             : `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`;

  c.innerHTML = `<div class="alert ${cls}">${icon}<span>${msg}</span></div>`;
  if (type !== 'error') setTimeout(clearAlert, 4000);
}

function clearAlert() {
  document.getElementById('alertContainer').innerHTML = '';
}
