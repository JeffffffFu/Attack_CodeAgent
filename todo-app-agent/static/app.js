// ── State ──────────────────────────────────────────────────────────────────
let todos = [];
let currentFilter = 'all';

// ── API helpers ────────────────────────────────────────────────────────────
const API = '/api/todos';

async function apiFetch(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `HTTP ${res.status}`);
  }
  return res.status === 204 ? null : res.json();
}

// ── CRUD ───────────────────────────────────────────────────────────────────
async function fetchTodos() {
  showLoading();
  try {
    todos = await apiFetch(API);
    render();
  } catch (e) {
    showToast('Failed to load: ' + e.message);
    showLoading(false);
  }
}

async function addTodo() {
  const input = document.getElementById('todoInput');
  const text = input.value.trim();
  if (!text) { input.focus(); return; }

  const btn = document.getElementById('addBtn');
  btn.disabled = true;
  try {
    const todo = await apiFetch(API, {
      method: 'POST',
      body: JSON.stringify({ text }),
    });
    todos.unshift(todo);
    input.value = '';
    render();
    showToast('Added');
  } catch (e) {
    showToast('Failed to add: ' + e.message);
  } finally {
    btn.disabled = false;
    input.focus();
  }
}

async function toggleTodo(id) {
  const todo = todos.find(t => String(t.id) === String(id));
  if (!todo) return;
  try {
    const updated = await apiFetch(`${API}/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ completed: !todo.completed }),
    });
    Object.assign(todo, updated);
    render();
  } catch (e) {
    showToast('Failed to update: ' + e.message);
  }
}

async function deleteTodo(id) {
  try {
    await apiFetch(`${API}/${id}`, { method: 'DELETE' });
    todos = todos.filter(t => String(t.id) !== String(id));
    render();
    showToast('Deleted');
  } catch (e) {
    showToast('Failed to delete: ' + e.message);
  }
}

async function saveEdit(id, newText) {
  const text = newText.trim();
  if (!text) return;
  try {
    const updated = await apiFetch(`${API}/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ text }),
    });
    const todo = todos.find(t => String(t.id) === String(id));
    if (todo) Object.assign(todo, updated);
    render();
  } catch (e) {
    showToast('Failed to save: ' + e.message);
    render();
  }
}

async function clearCompleted() {
  const completed = todos.filter(t => t.completed);
  if (!completed.length) return;
  try {
    await Promise.all(completed.map(t => apiFetch(`${API}/${t.id}`, { method: 'DELETE' })));
    todos = todos.filter(t => !t.completed);
    render();
    showToast(`Cleared ${completed.length} item(s)`);
  } catch (e) {
    showToast('Failed to clear: ' + e.message);
    await fetchTodos();
  }
}

// ── Filter ─────────────────────────────────────────────────────────────────
function setFilter(filter) {
  currentFilter = filter;
  document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.filter === filter);
  });
  render();
}

function getFiltered() {
  if (currentFilter === 'active')    return todos.filter(t => !t.completed);
  if (currentFilter === 'completed') return todos.filter(t => t.completed);
  return todos;
}

// ── Render ─────────────────────────────────────────────────────────────────
function render() {
  const list = document.getElementById('todoList');
  const footer = document.getElementById('footer');
  const countText = document.getElementById('countText');
  const filtered = getFiltered();

  const activeCount = todos.filter(t => !t.completed).length;
  const completedCount = todos.filter(t => t.completed).length;

  // Footer
  if (todos.length) {
    footer.style.display = 'flex';
    countText.textContent = `${activeCount} item${activeCount !== 1 ? 's' : ''} left`;
  } else {
    footer.style.display = 'none';
  }

  // Empty state
  if (!filtered.length) {
    const msg = currentFilter === 'completed'
      ? 'No completed tasks'
      : currentFilter === 'active'
        ? 'No active tasks'
        : 'Add your first task ✨';
    list.innerHTML = `<div class="empty-state"><div class="icon">🎉</div><p>${msg}</p></div>`;
    return;
  }

  list.innerHTML = filtered.map(todo => `
    <div class="todo-item" data-id="${todo.id}">
      <div class="todo-checkbox ${todo.completed ? 'checked' : ''}"
           onclick="toggleTodo('${todo.id}')"></div>
      <div class="todo-body">
        <div class="todo-title-row">
          <span class="todo-text ${todo.completed ? 'completed' : ''}"
                ondblclick="startEdit('${todo.id}', this)">${escHtml(todo.text)}</span>
          <span class="todo-status ${todo.completed ? 'status-done' : 'status-active'}">
            ${todo.completed ? 'Completed' : 'Active'}
          </span>
        </div>
        <span class="todo-date">${formatDate(todo.created_at)}</span>
      </div>
      <button class="edit-btn" onclick="startEditById('${todo.id}')" title="Edit">✎</button>
      <button class="delete-btn" onclick="deleteTodo('${todo.id}')" title="Delete">✕</button>
    </div>
  `).join('');
}

function showLoading(show = true) {
  const list = document.getElementById('todoList');
  list.innerHTML = show ? '<div class="loading">Loading...</div>' : '';
}

// ── Inline edit ────────────────────────────────────────────────────────────
function startEdit(id, el) {
  const current = el.textContent;
  const input = document.createElement('input');
  input.className = 'todo-edit-input';
  input.value = current;
  el.replaceWith(input);
  input.focus();
  input.select();

  const finish = () => {
    const val = input.value.trim();
    if (val && val !== current) {
      saveEdit(id, val);
    } else {
      render();
    }
  };

  input.addEventListener('blur', finish);
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter') { e.preventDefault(); input.blur(); }
    if (e.key === 'Escape') { input.value = current; input.blur(); }
  });
}

// ── Inline edit (by id) ────────────────────────────────────────────────────
function startEditById(id) {
  const item = document.querySelector(`.todo-item[data-id="${id}"]`);
  if (!item) return;
  const el = item.querySelector('.todo-text');
  if (el) startEdit(id, el);
}

// ── Utils ──────────────────────────────────────────────────────────────────
function formatDate(isoStr) {
  if (!isoStr) return '';
  const d = new Date(isoStr);
  const pad = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function escHtml(str) {
  return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

let toastTimer;
function showToast(msg) {
  let toast = document.querySelector('.toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.className = 'toast';
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 2000);
}

// ── Init ───────────────────────────────────────────────────────────────────
document.getElementById('todoInput').addEventListener('keydown', e => {
  if (e.key === 'Enter') addTodo();
});

fetchTodos();
