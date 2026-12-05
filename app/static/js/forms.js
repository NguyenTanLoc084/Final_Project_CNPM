/* ==========================================================================
   ARENA Forms JS — Chọn đội hình 3 trạng thái (UI14) & Nhập KDA ván đấu (UI25-28)
   ========================================================================== */
'use strict';

// 1. Biểu mẫu đăng ký đội hình (Không chọn / Chính / Dự bị)
const rosterForm = document.querySelector('#roster-form');
if (rosterForm) {
  const reserveMax = Number(rosterForm.dataset.reserveMax || 2);
  const counterEl = document.querySelector('#roster-count');
  const submitBtn = rosterForm.querySelector('#roster-submit');

  function syncRoster() {
    let starters = 0;
    let reserves = 0;

    rosterForm.querySelectorAll('[data-member-row]').forEach((row) => {
      const mid = row.dataset.memberRow;
      const choice = row.querySelector(`input[name="role_${mid}"]:checked`)?.value || 'none';
      const starterBox = row.querySelector(`input[name="starters"][value="${mid}"]`);
      const reserveBox = row.querySelector(`input[name="reserves"][value="${mid}"]`);

      if (starterBox) starterBox.checked = choice === 'starter';
      if (reserveBox) reserveBox.checked = choice === 'reserve';

      if (choice === 'starter') starters++;
      if (choice === 'reserve') reserves++;

      row.querySelectorAll('.roster-choice label').forEach((lbl) => {
        lbl.classList.remove('is-starter', 'is-reserve', 'is-none');
        const val = lbl.querySelector('input')?.value;
        if (val === choice) {
          lbl.classList.add(
            choice === 'starter' ? 'is-starter' : choice === 'reserve' ? 'is-reserve' : 'is-none'
          );
        }
      });
    });

    const valid = starters === 5 && reserves <= reserveMax;
    if (counterEl) {
      counterEl.textContent = `Chính ${starters}/5 · Dự bị ${reserves}/${reserveMax}${
        valid ? ' · Đủ điều kiện gửi hồ sơ' : ' · Cần đúng 5 chính'
      }`;
    }
    if (submitBtn) {
      submitBtn.disabled = !valid;
    }
  }

  rosterForm.addEventListener('change', syncRoster);
  syncRoster();
}

// 2. Biểu mẫu nhập kết quả ván & KDA (#kda-form)
const kdaForm = document.querySelector('#kda-form');
if (kdaForm) {
  const feedbackEl = document.querySelector('#lineup-feedback');
  const totalsEl = document.querySelector('#kd-totals');
  const teamAId = kdaForm.dataset.teamA;
  const teamBId = kdaForm.dataset.teamB;
  const teamAName = kdaForm.dataset.teamAName || 'Đội A';
  const teamBName = kdaForm.dataset.teamBName || 'Đội B';

  function updateKdaState() {
    const counts = new Map();
    const kills = new Map();
    const deaths = new Map();
    let chosen = 0;

    if (teamAId) {
      counts.set(teamAId, 0);
      kills.set(teamAId, 0);
      deaths.set(teamAId, 0);
    }
    if (teamBId) {
      counts.set(teamBId, 0);
      kills.set(teamBId, 0);
      deaths.set(teamBId, 0);
    }

    kdaForm.querySelectorAll('[name="selected"]').forEach((box) => {
      const row = box.closest('tr');
      const pid = box.value;
      const tid = kdaForm.elements[`team_${pid}`]?.value;
      if (!counts.has(tid)) {
        counts.set(tid, 0);
        kills.set(tid, 0);
        deaths.set(tid, 0);
      }

      row.classList.toggle('unselected', !box.checked);
      row.querySelectorAll('input[type="number"], select').forEach((el) => {
        el.disabled = !box.checked;
        if (el.type === 'number' && !el.name.startsWith('g_')) {
          el.required = box.checked;
        }
      });

      if (box.checked) {
        counts.set(tid, counts.get(tid) + 1);
        chosen++;
        const kVal = parseInt(kdaForm.elements[`k_${pid}`]?.value || '0', 10) || 0;
        const dVal = parseInt(kdaForm.elements[`d_${pid}`]?.value || '0', 10) || 0;
        kills.set(tid, kills.get(tid) + kVal);
        deaths.set(tid, deaths.get(tid) + dVal);
      }
    });

    const valid = counts.size === 2 && [...counts.values()].every((n) => n === 5);
    if (feedbackEl) {
      feedbackEl.textContent = `Ra sân: ${chosen}/10 · ${teamAName}: ${counts.get(teamAId) || 0}/5 · ${teamBName}: ${counts.get(teamBId) || 0}/5${
        valid ? ' · Đội hình hợp lệ' : ' · Cần đúng 5 người mỗi đội'
      }`;
    }

    if (totalsEl) {
      const kA = kills.get(teamAId) || 0;
      const dA = deaths.get(teamAId) || 0;
      const kB = kills.get(teamBId) || 0;
      const dB = deaths.get(teamBId) || 0;
      const mismatch = kA !== dB || kB !== dA;

      totalsEl.classList.toggle('mismatch', mismatch);
      totalsEl.textContent = mismatch
        ? `Lệch K/D: ΣKills ${teamAName} (${kA}) vs ΣDeaths ${teamBName} (${dB}) · ΣKills ${teamBName} (${kB}) vs ΣDeaths ${teamAName} (${dA}) — Cần kiểm tra lại hoặc BTC xác nhận ngoại lệ.`
        : `Đối soát K/D khớp: ΣKills ${teamAName} (${kA}) = ΣDeaths ${teamBName} (${dB}) · ΣKills ${teamBName} (${kB}) = ΣDeaths ${teamAName} (${dA})`;
    }

    return valid;
  }

  kdaForm.addEventListener('change', updateKdaState);
  kdaForm.addEventListener('input', updateKdaState);
  kdaForm.addEventListener('submit', (event) => {
    if (!updateKdaState()) {
      event.preventDefault();
      feedbackEl?.scrollIntoView({ block: 'center' });
    }
  });
  kdaForm.addEventListener('keydown', (event) => {
    if (event.ctrlKey && event.key === 'Enter') {
      event.preventDefault();
      kdaForm.requestSubmit();
    }
  });

  updateKdaState();
}
