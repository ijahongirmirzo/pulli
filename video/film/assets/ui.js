// The Pulli window, live: every number comes from one fraction, so any frame can be drawn alone.
// The sample copy and the wording are the app's (Snapshots.swift, CopyScreens.swift).
window.PulliUI = (() => {
  const files = Array.from({ length: 74 }, (_, i) => {
    const video = i % 9 === 4, day = 1 + Math.floor(i / 3), p = n => String(n).padStart(2, "0");
    return { name: `202609${p(day)}_${p(9 + i % 3)}${p(i % 60)}${p(i % 50)}.${video ? "mp4" : "jpg"}`, size: video ? 120e6 + i * 1e6 : 3.9e6 + i * 11e3 };
  });
  const total = files.reduce((sum, f) => sum + f.size, 0), speed = 31.4e6;
  const bytes = v => v >= 1e9 ? (v / 1e9).toFixed(2) + " GB" : v >= 1e6 ? (v / 1e6).toFixed(1).replace(/\.0$/, "") + " MB" : Math.round(v / 1e3) + " KB";
  const state = f => {
    const done = total * f;
    let finished = 0, sum = 0;
    while (finished < files.length && sum + files[finished].size <= done) sum += files[finished++].size;
    return { done, finished, current: files[finished], currentDone: done - sum };
  };
  const icon = {
    phone: '<path d="M7 2h10a1.5 1.5 0 0 1 1.5 1.5v17A1.5 1.5 0 0 1 17 22H7a1.5 1.5 0 0 1-1.5-1.5v-17A1.5 1.5 0 0 1 7 2z"/><path d="M10.5 19h3"/>',
    copies: '<path d="M12 3v13M6.5 11l5.5 5.5 5.5-5.5M4 21h16"/>',
    history: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    attention: '<path d="M12 3 2.5 20h19L12 3z"/><path d="M12 10v4.5M12 17.5v.2"/>',
    settings: '<circle cx="12" cy="12" r="3.2"/><circle cx="12" cy="12" r="8.6"/>',
  };
  const svg = name => `<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icon[name]}</svg>`;
  const R = 153, ROUND = 2 * Math.PI * R;

  function mount(selector) {
    const el = document.querySelector(selector);
    el.classList.add("pw");
    el.innerHTML = `
      <div class="lights"><i style="left:20px;background:#FF5F57"></i><i style="left:40px;background:#FEBC2E"></i><i style="left:60px;background:#28C840"></i></div>
      <div class="bar-title"></div>
      <div class="side">
        <div class="nav" style="top:92px">${svg("phone")}myGalaxy</div>
        <div class="nav on" style="top:144px">${svg("copies")}Copies</div>
        <div class="nav" style="top:196px">${svg("history")}History</div>
        <div class="nav" style="top:248px">${svg("attention")}Attention<span class="badge">2</span></div>
        <div class="nav" style="top:644px">${svg("settings")}Settings</div>
      </div>
      <div class="panel">
        <div class="ring"><svg viewBox="0 0 330 330"><circle cx="165" cy="165" r="${R}" fill="none" stroke="rgba(255,255,255,.2)" stroke-width="10"/>
          <circle class="arc" cx="165" cy="165" r="${R}" fill="none" stroke-width="10" stroke-linecap="round"/></svg>
          <img class="art" src="assets/art/phone-blue.png" style="left:-59px;top:-82px;width:447px;height:475px"><div class="pill"></div></div>
        <div class="right"></div>
      </div>`;
    return el;
  }

  const copying = f => {
    const s = state(f), recent = [];
    for (let i = Math.max(0, s.finished - 4); i < s.finished; i++) recent.push(files[i]);
    const left = Math.max(1, Math.round((total - s.done) / speed));
    const row = (file, mark) => `<div class="row"><div class="ic"></div>${file.name}<span class="sz">${bytes(file.size)}</span><span class="st">${mark}</span></div>`;
    return `<h3>Copying from myGalaxy…</h3>
      <div class="chips"><span class="chip">31 MB/s</span><span class="chip">${left} s left</span></div>
      <div class="chips"><span class="chip">${s.finished} of 74 files · ${bytes(s.done)} of ${bytes(total)}</span></div>
      <div>${recent.map(file => row(file, "✓")).join("")}${s.current ? row(s.current, "◐") : ""}</div>
      <div class="foot"><span class="hint">USB 2 link: about 8 s with a USB 3 cable.</span><span class="btn">Pause</span><span class="btn">Stop</span></div>`;
  };
  const paused = (f, headline, detail, status, button) => {
    const s = state(f);
    return `<h3>${headline}</h3><p class="p">${detail}</p>
      <div><div class="fact"><span>Finished</span><b>${s.finished} files</b></div>
      <div class="fact"><span>Resumes from</span><b>${s.current ? s.current.name : ""} at ${bytes(s.currentDone)}</b></div>
      <div class="fact"><span>Still to copy</span><b>${74 - s.finished} files · ${bytes(total - s.done)}</b></div></div>
      <div class="foot"><span class="stat"><span class="dot"></span>${status}</span>${button ? `<span class="btn">${button}</span>` : ""}<span class="btn">Stop</span></div>`;
  };
  const views = {
    copying: { title: "Copying", color: "#4A6CF7", art: "phone-blue", html: copying },
    cable: { title: "Paused", color: "#FFB547", art: "phone-amber", html: f => paused(f, "Reconnect myGalaxy to continue",
      "The phone was unplugged. Everything copied so far is safe on your Mac. Plug it back in, into any port, and Pulli carries on by itself.", "Waiting for myGalaxy · the Mac stays awake") },
    disk: { title: "Paused", color: "#FFB547", art: "phone-amber-plugged", html: f => paused(f, "Your Mac needs more space",
      "The destination disk is full. Free up some space and Pulli continues by itself.", "Waiting", "Show Destination") },
    done: { title: "Copy finished", color: "#3CCB7F", art: "phone-blue", html: () => `<h3>Copy complete!</h3>
      <div class="fact" style="border:0"><span><b>74 files · ${bytes(total)}</b><br>safely copied to Downloads › myGalaxy</span></div>` },
  };

  function render(el, view, f) {
    const v = views[view], key = view + (view === "done" ? "" : Math.round(f * 2000));
    if (el.dataset.key === key) return;
    el.dataset.key = key;
    el.querySelector(".right").innerHTML = v.html(f);
    el.querySelector(".bar-title").textContent = v.title;
    const arc = el.querySelector(".arc"), art = el.querySelector(".art");
    arc.setAttribute("stroke", v.color);
    arc.setAttribute("stroke-dasharray", `${ROUND * f} ${ROUND}`);
    if (!art.src.endsWith(v.art + ".png")) art.src = `assets/art/${v.art}.png`;
    el.querySelector(".pill").textContent = Math.round(f * 100) + "%";
  }

  // The pointer, big enough to follow.
  const cursor = '<svg viewBox="0 0 24 24"><path d="M5 2.5v17l4.7-4.4 3 6.6 3-1.3-3-6.5h6.4z" fill="#111" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  // Headlines arrive word by word through a blur, as in the reference, and hold still.
  const split = selector => {
    const el = document.querySelector(selector);
    el.innerHTML = el.innerHTML.split(/<br\s*[^>]*>/i).map(part => part.trim().split(/\s+/).map(w => `<span class="w">${w} </span>`).join("")).join("<br>");
  };
  const words = (tl, selector, at, stagger = .09) => {
    split(selector);
    tl.fromTo(`${selector} .w`, { opacity: 0, filter: "blur(14px)" }, { opacity: 1, filter: "blur(0px)", duration: .42, stagger, ease: "power2.out" }, at);
  };
  const leave = (tl, selector, at) => tl.to(selector, { opacity: 0, filter: "blur(10px)", duration: .22, ease: "power2.in" }, at);
  // Places a point of the window (in points) at a stage position, at a zoom.
  const at = (px, py, zoom, sx = 960, sy = 540) => ({ x: sx - px * zoom, y: sy - py * zoom, scale: zoom });
  const FIT = at(620, 380, 1.35);
  return { mount, render, cursor, bytes, total, files, words, leave, at, FIT };
})();
