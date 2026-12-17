// 听力页 · 本地交互（纯离线，无外部依赖）
// 数据来自 data.js（window.DATA），由 export_web_data.py 生成。
(function () {
  const DATA = window.DATA || [];
  const $ = (id) => document.getElementById(id);
  const list = $("list");
  const elBook = $("filter-book");
  const elKind = $("filter-kind");
  const elTrans = $("filter-trans");
  const elCount = $("count-text");
  const btnPlayAll = $("btn-play-all");
  const btnStop = $("btn-stop");

  let pool = [];
  let playing = false;
  let currentIdx = -1;
  let audioEl = null;
  let currentUtter = null;
  let jaVoice = null;

  const optAll = document.createElement("option");
  optAll.value = "全部"; optAll.textContent = "全部分册";
  elBook.appendChild(optAll);
  [...new Set(DATA.map((d) => d.book))].forEach((b) => {
    const opt = document.createElement("option");
    opt.value = b; opt.textContent = b;
    elBook.appendChild(opt);
  });

  function refreshVoices() {
    if (!("speechSynthesis" in window)) return;
    const ja = speechSynthesis.getVoices().filter((v) => /^ja(-|_)/i.test(v.lang));
    jaVoice = ja.find((v) => /male|男|keita|ichiro|naoki|takumi|haruto|kaito|shun/i.test(v.name))
      || ja[0] || null;
  }
  refreshVoices();
  if ("speechSynthesis" in window) speechSynthesis.onvoiceschanged = refreshVoices;

  function esc(s) {
    return String(s || "").replace(/[&<>"']/g, (ch) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
  }

  function filtered() {
    const b = elBook.value, k = elKind.value, onlyT = elTrans.checked;
    return DATA.filter((d) =>
      (b === "全部" || d.book === b) &&
      (k === "全部" || d.kind === k) &&
      (!onlyT || d.kind === "word" || d.trans)
    );
  }

  function group(rows) {
    const map = new Map();
    rows.forEach((d) => {
      const key = d.head || d.plain;
      if (!map.has(key)) map.set(key, { head: key, word: null, examples: [] });
      const g = map.get(key);
      if (d.kind === "word") g.word = d;
      else g.examples.push(d);
    });
    return [...map.values()];
  }

  function render() {
    const rows = filtered();
    const groups = group(rows);
    pool = [];
    list.innerHTML = "";
    let n = 0;

    if (!rows.length) {
      list.innerHTML = '<div class="group">没有匹配的条目</div>';
      elCount.textContent = "0 条";
      return;
    }

    groups.forEach((g) => {
      const groupEl = document.createElement("div");
      groupEl.className = "group";

      if (g.word) {
        const idx = pool.length;
        pool.push(g.word);
        const kana = g.word.kana && g.word.kana !== g.word.plain
          ? `<div class="word-kana">${esc(g.word.kana)}</div>` : "";
        const trans = g.word.trans ? `<div class="word-trans">${esc(g.word.trans)}</div>` : "";
        const headEl = document.createElement("div");
        headEl.className = "word-head";
        headEl.dataset.idx = idx;
        headEl.innerHTML = `
          <button class="speak-btn" aria-label="朗读词条">🔊</button>
          <div class="word-body">
            <div class="word-plain">${esc(g.word.plain)}</div>
            ${kana}${trans}
          </div>`;
        headEl.querySelector(".speak-btn").addEventListener("click", () => { stopAll(); playIndex(idx); });
        groupEl.appendChild(headEl);
        n++;
      }

      if (g.examples.length) {
        const exList = document.createElement("div");
        exList.className = "ex-list";
        g.examples.forEach((ex) => {
          const idx = pool.length;
          pool.push(ex);
          const kana = ex.kana && ex.kana !== ex.plain
            ? `<div class="ex-kana">${esc(ex.kana)}</div>` : "";
          const trans = ex.trans ? `<div class="ex-trans">${esc(ex.trans)}</div>` : "";
          const exEl = document.createElement("div");
          exEl.className = "ex-item";
          exEl.dataset.idx = idx;
          exEl.innerHTML = `
            <button class="speak-btn" aria-label="朗读例句">🔊</button>
            <div class="ex-body">
              <div class="row"><span class="speaker">${esc(ex.speaker)}</span></div>
              <div class="ex-plain">${esc(ex.plain)}</div>
              ${kana}${trans}
            </div>`;
          exEl.querySelector(".speak-btn").addEventListener("click", () => { stopAll(); playIndex(idx); });
          exList.appendChild(exEl);
          n++;
        });
        groupEl.appendChild(exList);
      }

      list.appendChild(groupEl);
    });

    elCount.textContent = `${n} 条`;
  }

  function stopAll() {
    playing = false;
    if (audioEl) { audioEl.pause(); audioEl.currentTime = 0; }
    if ("speechSynthesis" in window) speechSynthesis.cancel();
    currentUtter = null;
    markPlaying(-1);
    btnStop.disabled = true;
    btnPlayAll.disabled = false;
  }

  function markPlaying(i) {
    list.querySelectorAll(".playing").forEach((x) => x.classList.remove("playing"));
    if (i >= 0) {
      const node = list.querySelector(`[data-idx="${i}"]`);
      if (node) node.classList.add("playing");
    }
  }

  function speakFallback(text, onEnd) {
    if (!("speechSynthesis" in window)) { onEnd && onEnd(); return; }
    const busy = speechSynthesis.speaking || speechSynthesis.pending;
    if (busy) speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "ja-JP"; u.rate = 0.92; u.volume = 1;
    if (!jaVoice) refreshVoices();
    if (jaVoice) u.voice = jaVoice;
    currentUtter = u;
    u.onend = () => { if (currentUtter === u) onEnd && onEnd(); };
    u.onerror = () => { if (currentUtter === u) onEnd && onEnd(); };
    const delay = busy ? 200 : 60;
    setTimeout(() => { if (currentUtter === u) speechSynthesis.speak(u); }, delay);
  }

  function playIndex(i) {
    if (i < 0 || i >= pool.length) { stopAll(); return; }
    const d = pool[i];
    currentIdx = i;
    markPlaying(i);
    btnStop.disabled = false;
    btnPlayAll.disabled = true;

    const next = () => {
      if (playing && i + 1 < pool.length) playIndex(i + 1);
      else stopAll();
    };

    const src = d.file || "";
    if (src) {
      if (!audioEl) audioEl = new Audio();
      audioEl.src = src;
      audioEl.onended = next;
      audioEl.onerror = () => speakFallback(d.kana || d.plain, next);
      audioEl.play().catch(() => speakFallback(d.kana || d.plain, next));
    } else {
      speakFallback(d.kana || d.plain, next);
    }
  }

  btnPlayAll.addEventListener("click", () => {
    if (!pool.length) return;
    playing = true;
    playIndex(0);
  });
  btnStop.addEventListener("click", stopAll);

  [elBook, elKind, elTrans].forEach((n) => n.addEventListener("change", () => { stopAll(); render(); }));

  if ("speechSynthesis" in window) {
    try {
      const u = new SpeechSynthesisUtterance("あ");
      u.lang = "ja-JP"; u.volume = 0; u.rate = 1;
      setTimeout(() => speechSynthesis.speak(u), 300);
    } catch (e) {}
  }

  render();
})();
