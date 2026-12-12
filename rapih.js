(() => {
  const css = `
  body{padding:16px 12px 32px;background:#0a1526;line-height:1.5}
  .container{display:grid;gap:12px;grid-template-columns:minmax(0,1fr)}
  .card{margin:0;border-radius:14px}
  .container>.live-indicator{position:static;justify-self:end;box-shadow:none}
  .brand-tag{text-transform:none;letter-spacing:0;font-size:.8rem}
  h1{font-size:1.25rem}
  .metrics{gap:8px}
  .metric{padding:10px;text-align:center;display:flex;flex-direction:column;justify-content:space-between}
  .section-title{font-size:1rem}
  .paired-rows,.stack{grid-template-columns:minmax(0,1fr)}
  .aligned-row{align-items:stretch}
  .aligned-row button{min-width:104px}
  input,select,button,a.btn-dl{min-height:44px;font-family:inherit}
  input,select{font-size:16px}
  .section-head button{min-height:36px}
  .item{padding:12px;min-width:0}
  .item-title,.item-desc,.slot-info{overflow-wrap:anywhere}
  .item-bottom{display:grid;gap:10px}
  .item .controls{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  .modal-head .controls{display:flex}
  video.player{display:block}
  :focus-visible{outline:2px solid var(--sky);outline-offset:2px}
  /* Tema terang */
  :root{color-scheme:light;--bg-top:#eef4ff;--bg-bot:#f3f6fb;--surface:#fff;--surface-2:#f4f7fd;--text:#0f172a;--muted:#475569;--green:#047857;--sky:#0369a1;--line:#d5deec;--amber:#b45309;--red:#dc2626}
  body{background:#eaf1fc}
  .card{box-shadow:0 2px 8px rgba(30,64,120,.08)}
  input,select{background:#fff;border-color:#b6c4da}
  .progress-bar{background:#dbe4f3}
  .log-box{background:#f8fafc;color:#1e293b}
  .key-item{background:#fff}
  .key-mask{color:#334155}
  .app-lock{background:#eaf1fc}
  .lock-box,.modal-card{border-color:var(--line);box-shadow:0 16px 40px rgba(30,64,120,.18)}
  .forgot-corner-btn{background:#fff;border-color:var(--line)}
  .live-indicator{background:#dcfce7;color:#166534;border-color:#86efac}
  .live-indicator.standby{background:#fef3c7;color:#92400e;border-color:#fcd34d}
  .pill{background:#e0f2fe;color:#075985}
  .pill.approved,.pill.valid{background:#dcfce7;color:#166534}
  .pill.revision{background:#fef3c7;color:#92400e}
  .pill.expired{background:#fee2e2;color:#991b1b}
  .pill.unknown{background:#e2e8f0;color:#334155}
  .toast{background:#fff;box-shadow:0 6px 20px rgba(30,64,120,.2)}`;
  document.head.appendChild(Object.assign(document.createElement("style"), { textContent: css }));

  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", "#eaf1fc");

  const $ = (q) => document.querySelector(q);
  $(".container").prepend($("#machineBadge"));
  $("h1").textContent = "Periksa & setujui video hari ini";
  ["Tanggal", "Jumlah video", "Disetujui"].forEach((t, i) => {
    document.querySelectorAll(".metric-label")[i].textContent = t;
  });
  $("#reqNote").placeholder = "Catatan revisi...";
  const copyBtn = $('button[onclick="copyCmd()"]');
  copyBtn.textContent = "Salin catatan";

  // Catatan disalin polos, cocok untuk kolom request_prompt di workflow
  window.copyCmd = () => {
    const note = $("#reqNote").value.trim().slice(0, 140);
    if (!note) return notify("Catatan masih kosong");
    copyVal(note, "Catatan disalin");
  };

  const render = window.renderSelectedRun;
  window.renderSelectedRun = (idx) => {
    render(idx);
    const names = { "Approve": "Setujui", "APPROVED": "Disetujui", "REVISI": "Revisi", "PERLU CEK": "Perlu dicek" };
    document.querySelectorAll("#videoContainer button, #videoContainer .pill").forEach((el) => {
      const t = el.textContent.trim();
      if (names[t]) el.textContent = names[t];
    });
  };

  // Gabungkan run per tanggal supaya progres dihitung x/12 per hari
  const load = window.loadHistory;
  window.loadHistory = async () => {
    await load();
    const days = new Map();
    (store.runs || []).forEach((r, i) => {
      const d = String(r.date || "Run #" + (i + 1)).replace(/^(\d{4}-\d{2}-\d{2}).*/, "$1");
      const g = days.get(d) || { date: d, count: 0, videos: [] };
      const vids = (r.videos || []).map((v) => ({
        ...v,
        // tanda petik lurus bisa merusak tombol salin
        title: String(v.title || "").replace(/'/g, "’"),
        description: String(v.description || "").replace(/'/g, "’"),
      }));
      g.videos.push(...vids);
      g.count += vids.length || Number(r.count || 0);
      days.set(d, g);
    });
    store.runs = [...days.values()];
    if (!store.runs.length) return;
    const picker = $("#runPicker");
    picker.replaceChildren(...store.runs.map((r, i) => new Option(`${r.date} (${r.count} video)`, i)));
    picker.value = String(store.runs.length - 1);
    window.renderSelectedRun(store.runs.length - 1);
  };
  $('button[onclick="loadHistory()"]').textContent = "Muat ulang";
  setTimeout(window.loadHistory, 1500);
})();
