'use strict';

// Bỏ dấu tiếng Việt để tìm kiếm giải, đội, tài khoản
function boDau(str) {
  return String(str || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'd')
    .toLowerCase()
    .trim();
}

// Chuyển sáng / tối (mặc định giao diện sáng cho dễ nhìn)
const themeBtn = document.querySelector('.theme-toggle');
function setTheme(mode) {
  document.documentElement.dataset.theme = mode;
  if (themeBtn) themeBtn.textContent = mode === 'dark' ? 'Sáng' : 'Tối';
}
try {
  setTheme(localStorage.getItem('arena-theme') || 'light');
} catch {
  setTheme('light');
}
themeBtn?.addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  setTheme(next);
  try { localStorage.setItem('arena-theme', next); } catch {}
});

// Đánh dấu link đang mở trên thanh menu
document.querySelectorAll('.nav-links a').forEach((a) => {
  if (new URL(a.href).pathname === location.pathname) a.classList.add('active');
});

// Nút in PDF và quay lại
document.querySelectorAll('[data-print]').forEach((b) => b.addEventListener('click', () => window.print()));
document.querySelectorAll('[data-back]').forEach((b) =>
  b.addEventListener('click', () => (history.length > 1 ? history.back() : location.assign('/')))
);

// Nút hiện / ẩn mật khẩu
document.querySelectorAll('input[type="password"]').forEach((input) => {
  const wrap = document.createElement('div');
  wrap.className = 'pw-wrap';
  input.before(wrap);
  wrap.append(input);
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.textContent = 'Hiện';
  btn.addEventListener('click', () => {
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    btn.textContent = show ? 'Ẩn' : 'Hiện';
  });
  wrap.append(btn);
});

// Xác nhận trước khi gửi form và tránh bấm 2 lần
document.querySelectorAll('form').forEach((form) => {
  form.addEventListener('submit', (e) => {
    if (form.dataset.confirm && !confirm(form.dataset.confirm)) {
      e.preventDefault();
      return;
    }
    if (form.dataset.sending) {
      e.preventDefault();
      return;
    }
    form.dataset.sending = '1';
  });
});

// Chuyển tab và nhớ theo #hash
document.querySelectorAll('[data-tabs]').forEach((box) => {
  const tabs = [...box.querySelectorAll('[role="tab"]')];
  const panels = [...box.querySelectorAll('[role="tabpanel"]')];
  function openTab(id, updateHash) {
    const chosen = tabs.find((t) => t.dataset.tab === id) || tabs[0];
    if (!chosen) return;
    tabs.forEach((t) => t.setAttribute('aria-selected', String(t === chosen)));
    panels.forEach((p) => { p.hidden = p.id !== chosen.dataset.tab; });
    if (updateHash && history.replaceState) history.replaceState(null, '', '#' + chosen.dataset.tab);
  }
  tabs.forEach((t) => t.addEventListener('click', () => openTab(t.dataset.tab, true)));
  openTab(location.hash.replace(/^#/, ''), false);
});

// Tìm kiếm & lọc trạng thái giải ở trang chủ
const eventSearch = document.querySelector('#event-search');
let statusFilter = 'all';
function locGiai() {
  const rows = document.querySelectorAll('[data-event-name]');
  if (!rows.length) return;
  const key = boDau(eventSearch?.value || '');
  let count = 0;
  rows.forEach((row) => {
    const ok = boDau(row.dataset.eventName).includes(key)
      && (statusFilter === 'all' || row.dataset.eventStatus === statusFilter);
    row.hidden = !ok;
    if (ok) count++;
  });
  const empty = document.querySelector('#search-empty');
  if (empty) empty.hidden = count > 0;
  const label = document.querySelector('#filter-count');
  if (label) label.textContent = count + ' giải đấu';
}
eventSearch?.addEventListener('input', locGiai);
document.querySelectorAll('[data-filter]').forEach((btn) => {
  btn.addEventListener('click', () => {
    statusFilter = btn.dataset.filter;
    document.querySelectorAll('[data-filter]').forEach((b) => b.classList.toggle('active', b === btn));
    locGiai();
  });
});
locGiai();

// Tìm kiếm đội tuyển và tài khoản
function ganTimBang(inputId, attr, countId, emptyId, unit) {
  const input = document.querySelector(inputId);
  if (!input) return;
  const rows = [...document.querySelectorAll('[' + attr + ']')];
  input.addEventListener('input', () => {
    const key = boDau(input.value);
    let n = 0;
    rows.forEach((r) => {
      const ok = boDau(r.getAttribute(attr)).includes(key);
      r.hidden = !ok;
      if (ok) n++;
    });
    const c = document.querySelector(countId);
    if (c) c.textContent = n + ' ' + unit;
    const e = document.querySelector(emptyId);
    if (e) e.hidden = n > 0;
  });
}
ganTimBang('#team-search', 'data-team-name', '#team-count', '#team-search-empty', 'đội tuyển');
ganTimBang('#user-search', 'data-user-search', '#user-count', '#user-search-empty', 'tài khoản');
ganTimBang('#hero-search', 'data-hero-name', '#hero-count', '#hero-search-empty', 'tướng');

// Chọn đội hình 5 chính + tối đa 2 dự bị
const rosterForm = document.querySelector('#roster-form');
if (rosterForm) {
  const maxRes = Number(rosterForm.dataset.reserveMax || 2);
  const info = document.querySelector('#roster-count');
  const submitBtn = document.querySelector('#roster-submit');
  function capNhatDoiHinh() {
    let chinh = 0, dubi = 0;
    rosterForm.querySelectorAll('[data-member-row]').forEach((row) => {
      const id = row.dataset.memberRow;
      const val = row.querySelector(`input[name="role_${id}"]:checked`)?.value || 'none';
      const sBox = row.querySelector(`input[name="starters"][value="${id}"]`);
      const rBox = row.querySelector(`input[name="reserves"][value="${id}"]`);
      if (sBox) sBox.checked = val === 'starter';
      if (rBox) rBox.checked = val === 'reserve';
      if (val === 'starter') chinh++;
      if (val === 'reserve') dubi++;
      row.querySelectorAll('.roster-choice label').forEach((lbl) => {
        lbl.className = '';
        if (lbl.querySelector('input')?.value === val) {
          lbl.className = val === 'starter' ? 'is-starter' : val === 'reserve' ? 'is-reserve' : 'is-none';
        }
      });
    });
    const hopLe = chinh === 5 && dubi <= maxRes;
    if (info) info.textContent = `Chính ${chinh}/5 · Dự bị ${dubi}/${maxRes}${hopLe ? ' (Hợp lệ)' : ' (Cần đúng 5 chính)'}`;
    if (submitBtn) submitBtn.disabled = !hopLe;
  }
  rosterForm.addEventListener('change', capNhatDoiHinh);
  capNhatDoiHinh();
}

// Kiểm tra 10 người ra sân và đối soát tổng Kills / Deaths khi nhập ván
const kdaForm = document.querySelector('#kda-form');
if (kdaForm) {
  const feedback = document.querySelector('#lineup-feedback');
  const totals = document.querySelector('#kd-totals');
  const tA = kdaForm.dataset.teamA, tB = kdaForm.dataset.teamB;
  const nA = kdaForm.dataset.teamAName || 'Đội A', nB = kdaForm.dataset.teamBName || 'Đội B';

  function kiemTraKda() {
    const dem = { [tA]: 0, [tB]: 0 };
    const k = { [tA]: 0, [tB]: 0 };
    const d = { [tA]: 0, [tB]: 0 };
    let tong = 0;
    kdaForm.querySelectorAll('[name="selected"]').forEach((box) => {
      const row = box.closest('tr');
      const pid = box.value;
      const tid = kdaForm.elements['team_' + pid]?.value;
      row.classList.toggle('unselected', !box.checked);
      row.querySelectorAll('input[type="number"], select').forEach((el) => {
        el.disabled = !box.checked;
        if (el.type === 'number' && !el.name.startsWith('g_')) el.required = box.checked;
      });
      if (box.checked) {
        dem[tid] = (dem[tid] || 0) + 1;
        tong++;
        k[tid] += parseInt(kdaForm.elements['k_' + pid]?.value || '0', 10) || 0;
        d[tid] += parseInt(kdaForm.elements['d_' + pid]?.value || '0', 10) || 0;
      }
    });
    const ok = dem[tA] === 5 && dem[tB] === 5;
    if (feedback) feedback.textContent = `Ra sân: ${tong}/10 (${nA}: ${dem[tA]}/5, ${nB}: ${dem[tB]}/5)`;
    if (totals) {
      const lech = k[tA] !== d[tB] || k[tB] !== d[tA];
      totals.className = lech ? 'notice warn' : 'notice';
      totals.textContent = lech
        ? `Cảnh báo lệch K/D: ${nA} (${k[tA]}K/${d[tA]}D) - ${nB} (${k[tB]}K/${d[tB]}D). Chỉ BTC được lưu ngoại lệ.`
        : `K/D khớp: ${nA} ${k[tA]} Kills = ${nB} ${d[tB]} Deaths · ${nB} ${k[tB]} Kills = ${nA} ${d[tA]} Deaths`;
    }
    return ok;
  }
  kdaForm.addEventListener('change', kiemTraKda);
  kdaForm.addEventListener('input', kiemTraKda);
  kdaForm.addEventListener('submit', (e) => { if (!kiemTraKda()) e.preventDefault(); });
  kdaForm.addEventListener('keydown', (e) => { if (e.ctrlKey && e.key === 'Enter') { e.preventDefault(); kdaForm.requestSubmit(); } });
  kiemTraKda();

  // Gọi mô hình IsolationForest kiểm tra chỉ số KDA/Vàng bất thường
  const anomBtn = document.querySelector('#btn-check-anomaly');
  const anomBox = document.querySelector('#anomaly-result');
  anomBtn?.addEventListener('click', async () => {
    const rows = [];
    kdaForm.querySelectorAll('[name="selected"]:checked').forEach((box) => {
      const pid = box.value;
      const ign = box.closest('tr')?.querySelector('strong')?.textContent?.trim() || ('#' + pid);
      const gVal = kdaForm.elements['g_' + pid]?.value;
      rows.push({
        student_id: Number(pid),
        ign,
        kills: Number(kdaForm.elements['k_' + pid]?.value || 0),
        deaths: Number(kdaForm.elements['d_' + pid]?.value || 0),
        assists: Number(kdaForm.elements['a_' + pid]?.value || 0),
        gold: gVal === '' ? null : Number(gVal),
      });
    });
    const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
    anomBox.hidden = false;
    anomBox.className = 'notice';
    anomBox.textContent = 'Đang phân tích chỉ số bằng mô hình AI...';
    try {
      const res = await fetch(anomBtn.dataset.anomalyUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf },
        body: JSON.stringify({ duration: Number(kdaForm.elements.duration?.value || 1200), rows }),
      });
      if (!res.ok) throw new Error();
      const data = await res.json();
      if (!data.anomalies.length) {
        anomBox.className = 'notice success';
        anomBox.textContent = `Đã kiểm tra ${data.checked} tuyển thủ: không phát hiện chỉ số bất thường.`;
      } else {
        anomBox.className = 'notice warn';
        anomBox.textContent = 'Phát hiện bất thường: ' + data.anomalies.map((x) => `${x.ign} (${x.reason})`).join('; ');
      }
    } catch {
      anomBox.className = 'notice error';
      anomBox.textContent = 'Không thể chạy kiểm tra bất thường lúc này.';
    }
  });
}

// Sắp xếp bảng báo cáo
document.querySelectorAll('table[data-sortable] thead th.sortable').forEach((th) => {
  th.addEventListener('click', () => {
    const table = th.closest('table');
    const idx = th.cellIndex;
    const isNum = th.dataset.sortType === 'num';
    const asc = !th.classList.contains('sort-asc');
    table.querySelectorAll('th.sortable').forEach((h) => h.classList.remove('sort-asc', 'sort-desc'));
    th.classList.add(asc ? 'sort-asc' : 'sort-desc');
    const tbody = table.tBodies[0];
    [...tbody.rows]
      .sort((a, b) => {
        const av = a.cells[idx]?.dataset.sortVal ?? a.cells[idx]?.textContent.trim() ?? '';
        const bv = b.cells[idx]?.dataset.sortVal ?? b.cells[idx]?.textContent.trim() ?? '';
        return isNum ? (asc ? av - bv : bv - av) : (asc ? av.localeCompare(bv, 'vi') : bv.localeCompare(av, 'vi'));
      })
      .forEach((r) => tbody.appendChild(r));
  });
});

// Tự đồng bộ lịch & bảng xếp hạng mỗi 8 giây trên trang chi tiết giải
const liveEl = document.querySelector('[data-live-event]');
if (liveEl) {
  let sig = null;
  async function dongBo() {
    if (document.hidden) return;
    try {
      const res = await fetch(`/api/events/${liveEl.dataset.liveEvent}/state`, { cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json();
      const next = data.status + '|' + data.signature;
      if (sig !== null && next !== sig) {
        const html = await (await fetch(location.href, { cache: 'no-store' })).text();
        const doc = new DOMParser().parseFromString(html, 'text/html');
        for (const id of ['live-region', 'bracket-region', 'standings-region']) {
          const moi = doc.querySelector('#' + id), cu = document.querySelector('#' + id);
          if (moi && cu) cu.replaceWith(moi);
        }
      }
      sig = next;
      liveEl.textContent = 'Đã đồng bộ lúc ' + new Date().toLocaleTimeString('vi-VN');
    } catch {
      liveEl.textContent = 'Mất kết nối, đang thử lại...';
    }
  }
  dongBo();
  setInterval(dongBo, 8000);
}
