/* ==========================================================================
   ARENA Live Sync — Tự đồng bộ lịch, nhánh đấu và bảng xếp hạng mỗi 8 giây
   ========================================================================== */
'use strict';

const liveStatus = document.querySelector('[data-live-event]');
if (liveStatus) {
  let signature = null;
  let busy = false;

  async function pollEvent() {
    if (document.hidden || busy) return;
    busy = true;
    try {
      const res = await fetch(`/api/events/${liveStatus.dataset.liveEvent}/state`, {
        cache: 'no-store',
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      const nextSig = `${data.status}|${data.signature}`;

      if (signature !== null && nextSig !== signature) {
        const htmlRes = await fetch(location.href, { cache: 'no-store' });
        if (!htmlRes.ok) throw new Error('HTTP ' + htmlRes.status);
        const doc = new DOMParser().parseFromString(await htmlRes.text(), 'text/html');
        for (const id of ['live-region', 'bracket-region', 'standings-region']) {
          const incoming = doc.querySelector('#' + id);
          const current = document.querySelector('#' + id);
          if (incoming && current) {
            current.replaceWith(incoming);
          }
        }
      }

      signature = nextSig;
      const nowStr = new Date().toLocaleTimeString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      });
      liveStatus.textContent = `Đã đồng bộ lúc ${nowStr}`;
    } catch {
      liveStatus.textContent = 'Mất kết nối · tự thử lại sau 8 giây';
    } finally {
      busy = false;
    }
  }

  pollEvent();
  setInterval(pollEvent, 8000);
}
