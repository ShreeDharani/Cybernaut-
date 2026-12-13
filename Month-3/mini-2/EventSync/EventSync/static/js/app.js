function copyText(value, button) {
  if (!navigator.clipboard) { window.prompt("Copy this code:", value); return; }
  navigator.clipboard.writeText(value).then(() => {
    const old = button.textContent; button.textContent = "Copied ✓";
    setTimeout(() => button.textContent = old, 1600);
  }).catch(() => window.prompt("Copy this code:", value));
}
async function startLiveUpdates() {
  const target = document.getElementById("live-sessions");
  if (!target) return;
  const refresh = async () => {
    try {
      const response = await fetch("/api/live-summary", {headers: {"Accept":"application/json"}, cache:"no-store"});
      if (!response.ok) throw new Error("Server unavailable");
      const data = await response.json();
      const total = document.getElementById("total-checkins");
      if (total) total.textContent = data.total_checkins;
      const updated = document.getElementById("last-updated");
      if (updated) updated.textContent = "Updated " + new Date(data.server_time).toLocaleTimeString();
      target.innerHTML = data.sessions.length ? data.sessions.map(s => {
        const pct = Math.min(100, Math.round(s.count / s.capacity * 100));
        return `<div class="live-session"><div class="session-avatar">${escapeHtml(s.title.slice(0,1).toUpperCase())}</div><div class="live-session-info"><b>${escapeHtml(s.title)}</b><small>${escapeHtml(s.event)}</small><div class="progress"><i style="width:${pct}%"></i></div></div><div class="live-session-count"><b>${s.count}<small>/ ${s.capacity}</small></b><span>checked in</span></div></div>`;
      }).join("") : '<div class="empty-state">No active sessions at the moment.</div>';
    } catch (error) {
      const updated = document.getElementById("last-updated");
      if (updated) updated.textContent = "Connection interrupted · retrying";
    }
  };
  await refresh();
  window.setInterval(refresh, 5000);
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
}