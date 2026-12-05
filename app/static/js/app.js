/* ==========================================================================
   ARENA App JS — Menu di động, sáng/tối, tab, tìm kiếm không dấu, xác nhận
   ========================================================================== */
'use strict';

// Chuẩn hóa tiếng Việt không dấu để tìm kiếm
function normalizeVi(text) {
  return String(text || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'd')
    .toLocaleLowerCase('vi')
    .trim();
}

// 1. Ngăn kéo menu trên điện thoại
const menuToggle = document.querySelector('#menu-toggle');
const sidebar = document.querySelector('#sidebar');
const backdrop = document.querySelector('.nav-backdrop');

function closeMenu() {
  if (!sidebar) return;
  sidebar.classList.remove('visible');
  menuToggle?.setAttribute('aria-expanded', 'false');
  if (backdrop) backdrop.hidden = true;
}

menuToggle?.addEventListener('click', () => {
  const open = sidebar.classList.toggle('visible');
  menuToggle.setAttribute('aria-expanded', String(open));
  if (backdrop) backdrop.hidden = !open;
});
backdrop?.addEventListener('click', closeMenu);
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeMenu();
});
sidebar?.querySelectorAll('a').forEach((a) => a.addEventListener('click', closeMenu));

// 2. Chế độ sáng / tối (mặc định theo hệ thống, lưu vào localStorage)
const themeButton = document.querySelector('.theme-toggle');
function applyTheme(value) {
  document.documentElement.dataset.theme = value;
  themeButton?.setAttribute(
    'aria-label',
    value === 'light' ? 'Chuyển sang giao diện tối' : 'Chuyển sang giao diện sáng'
  );
  themeButton?.setAttribute(
    'title',
    value === 'light' ? 'Chuyển sang giao diện tối' : 'Chuyển sang giao diện sáng'
  );
}

let initialTheme = 'dark';
try {
  const saved = localStorage.getItem('arena-theme');
  if (saved === 'light' || saved === 'dark') {
    initialTheme = saved;
  } else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
    initialTheme = 'light';
  }
} catch {
  initialTheme = 'dark';
}
applyTheme(initialTheme);

themeButton?.addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
  applyTheme(next);
  try {
    localStorage.setItem('arena-theme', next);
  } catch {
    // Bỏ qua nếu trình duyệt chặn localStorage
  }
});

// 3. Đánh dấu mục điều hướng hiện tại
document.querySelectorAll('.nav-item').forEach((link) => {
  if (new URL(link.href).pathname === location.pathname) {
    link.classList.add('active');
    link.setAttribute('aria-current', 'page');
  }
});

// 4. Nút in PDF và quay lại
document.querySelectorAll('[data-print]').forEach((btn) =>
  btn.addEventListener('click', () => window.print())
);
document.querySelectorAll('[data-back]').forEach((btn) =>
  btn.addEventListener('click', () => {
    if (history.length > 1) history.back();
    else location.assign('/');
  })
);

// 5. Nút hiện/ẩn mật khẩu
document.querySelectorAll('input[type="password"]').forEach((input) => {
  const wrap = document.createElement('div');
  wrap.className = 'password-control';
  input.before(wrap);
  wrap.append(input);
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.textContent = 'Hiện';
  btn.setAttribute('aria-label', 'Hiện mật khẩu');
  btn.addEventListener('click', () => {
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    btn.textContent = show ? 'Ẩn' : 'Hiện';
    btn.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  });
  wrap.append(btn);
});

// 6. Xác nhận thao tác & chống bấm gửi 2 lần
document.querySelectorAll('form').forEach((form) => {
  form.addEventListener('submit', (event) => {
    if (form.dataset.confirm && !confirm(form.dataset.confirm)) {
      event.preventDefault();
      return;
    }
    if (form.dataset.sending) {
      event.preventDefault();
      return;
    }
    form.dataset.sending = '1';
    setTimeout(() => {
      form.querySelectorAll('button[type="submit"], button:not([type])').forEach((btn) => {
        btn.disabled = true;
        btn.dataset.label = btn.textContent;
        btn.textContent = 'Đang xử lý…';
      });
    }, 0);
  });
});

window.addEventListener('pageshow', () => {
  document.querySelectorAll('form').forEach((form) => {
    delete form.dataset.sending;
    form.querySelectorAll('button[data-label]').forEach((btn) => {
      btn.disabled = false;
      btn.textContent = btn.dataset.label;
      delete btn.dataset.label;
    });
  });
});

// 7. Hệ thống tab truy cập bằng bàn phím và đồng bộ hash URL
document.querySelectorAll('[data-tabs]').forEach((root) => {
  const buttons = [...root.querySelectorAll('[role="tab"]')];
  const panels = [...root.querySelectorAll('[role="tabpanel"]')];

  function activate(id, pushHash) {
    const target = buttons.find((b) => b.dataset.tab === id) || buttons[0];
    if (!target) return;
    const activeId = target.dataset.tab;
    buttons.forEach((b) => {
      const selected = b === target;
      b.setAttribute('aria-selected', String(selected));
      b.tabIndex = selected ? 0 : -1;
    });
    panels.forEach((p) => {
      p.hidden = p.id !== activeId;
    });
    if (pushHash && history.replaceState) {
      history.replaceState(null, '', '#' + activeId);
    }
  }

  buttons.forEach((btn, idx) => {
    btn.addEventListener('click', () => activate(btn.dataset.tab, true));
    btn.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        const next = buttons[(idx + 1) % buttons.length];
        next.focus();
        activate(next.dataset.tab, true);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        const prev = buttons[(idx - 1 + buttons.length) % buttons.length];
        prev.focus();
        activate(prev.dataset.tab, true);
      }
    });
  });

  const hashId = location.hash.replace(/^#/, '');
  activate(hashId, false);
  window.addEventListener('hashchange', () => {
    const nextHash = location.hash.replace(/^#/, '');
    if (nextHash) activate(nextHash, false);
  });
});

// 8. Tìm kiếm & lọc trạng thái giải đấu (Trang chủ)
const eventSearch = document.querySelector('#event-search');
let selectedFilter = 'all';
function filterEvents() {
  const cards = document.querySelectorAll('[data-event-name]');
  if (!cards.length) return;
  let found = 0;
  const key = normalizeVi(eventSearch?.value || '');
  cards.forEach((card) => {
    const matchName = normalizeVi(card.dataset.eventName).includes(key);
    const matchStatus = selectedFilter === 'all' || card.dataset.eventStatus === selectedFilter;
    card.hidden = !(matchName && matchStatus);
    if (!card.hidden) found++;
  });
  const empty = document.querySelector('#search-empty');
  if (empty) empty.hidden = found > 0;
  const count = document.querySelector('#filter-count');
  if (count) count.textContent = `${found} giải đấu`;
}
eventSearch?.addEventListener('input', filterEvents);
document.querySelectorAll('[data-filter]').forEach((btn) => {
  btn.addEventListener('click', () => {
    selectedFilter = btn.dataset.filter;
    document.querySelectorAll('[data-filter]').forEach((b) => {
      const active = b === btn;
      b.classList.toggle('active', active);
      b.setAttribute('aria-pressed', String(active));
    });
    filterEvents();
  });
});
filterEvents();

// 9. Tìm kiếm đội tuyển (UI10) và tài khoản (Quản trị)
function wireTableSearch(inputId, attr, countId, emptyId, unit) {
  const input = document.querySelector(inputId);
  if (!input) return;
  const rows = [...document.querySelectorAll(`[${attr}]`)];
  const countEl = document.querySelector(countId);
  const emptyEl = document.querySelector(emptyId);
  input.addEventListener('input', () => {
    const key = normalizeVi(input.value);
    let visible = 0;
    rows.forEach((row) => {
      const match = normalizeVi(row.getAttribute(attr)).includes(key);
      row.hidden = !match;
      if (match) visible++;
    });
    if (countEl) countEl.textContent = `${visible} ${unit}`;
    if (emptyEl) emptyEl.hidden = visible > 0;
  });
}
wireTableSearch('#team-search', 'data-team-name', '#team-count', '#team-search-empty', 'đội tuyển');
wireTableSearch('#user-search', 'data-user-search', '#user-count', '#user-search-empty', 'tài khoản');

// 10. Sắp xếp bảng báo cáo (tăng/giảm theo số hoặc chữ)
document.querySelectorAll('table[data-sortable]').forEach((table) => {
  const headers = [...table.querySelectorAll('thead th.sortable')];
  headers.forEach((th) => {
    th.addEventListener('click', () => {
      const colIndex = th.cellIndex;
      const isNum = th.dataset.sortType === 'num';
      const asc = !th.classList.contains('sort-asc');
      headers.forEach((h) => h.classList.remove('sort-asc', 'sort-desc'));
      th.classList.add(asc ? 'sort-asc' : 'sort-desc');
      const tbody = table.tBodies[0];
      const rows = [...tbody.rows];
      rows.sort((a, b) => {
        const av = a.cells[colIndex]?.dataset.sortVal ?? a.cells[colIndex]?.textContent.trim() ?? '';
        const bv = b.cells[colIndex]?.dataset.sortVal ?? b.cells[colIndex]?.textContent.trim() ?? '';
        if (isNum) {
          return asc ? Number(av) - Number(bv) : Number(bv) - Number(av);
        }
        return asc ? av.localeCompare(bv, 'vi') : bv.localeCompare(av, 'vi');
      });
      rows.forEach((r) => tbody.appendChild(r));
    });
  });
});
