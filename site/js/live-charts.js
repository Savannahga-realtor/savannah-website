/* Live market charts: ShowingTime+ InfoSparks embeds from the Savannah Multi-List, refreshed nightly.
   One chart shows at a time. Each chart is requested at the exact width of its frame, so it stays
   sharp and readable from phones to desktops. Charts load only when the section comes near the screen. */
(function () {
  var root = document.getElementById('live');
  if (!root) return;
  var BASE = 'https://sav.stats.showingtime.com/infoserv/s-v1/';
  var list = root.querySelector('[role=tablist]');
  var tabs = [].slice.call(root.querySelectorAll('[role=tab]'));
  var panel = document.getElementById('livePanel');
  var note = document.getElementById('liveNote');
  var frames = {}, cur = -1;

  function size() {
    var w = Math.round(panel.clientWidth) || 800;
    var h = Math.round(Math.min(560, Math.max(420, w * 0.58)));
    return { w: w, h: h };
  }
  function url(id, s) { return BASE + id + '?w=' + s.w + '&h=' + s.h; }

  function load(f, id, s) {
    f.classList.remove('on');
    f.src = url(id, s);
    f.setAttribute('data-w', s.w);
  }

  function show(i, focus) {
    var t = tabs[i], id = t.getAttribute('data-id'), s = size();
    cur = i;
    tabs.forEach(function (b, j) {
      b.setAttribute('aria-selected', j === i ? 'true' : 'false');
      b.tabIndex = j === i ? 0 : -1;
    });
    panel.setAttribute('aria-labelledby', t.id);
    panel.style.height = (s.h + panel.offsetHeight - panel.clientHeight) + 'px'; // room for the frame's border

    var b = document.createElement('b');
    b.textContent = t.textContent + '. ';
    note.textContent = '';
    note.appendChild(b);
    note.appendChild(document.createTextNode(t.getAttribute('data-note')));

    for (var k in frames) frames[k].hidden = (k !== id);
    var f = frames[id];
    if (!f) {
      f = document.createElement('iframe');
      f.title = t.textContent + ', Chatham County, month by month';
      f.addEventListener('load', function () { this.classList.add('on'); });
      panel.appendChild(f);
      frames[id] = f;
      load(f, id, s);
    } else if (Math.abs((+f.getAttribute('data-w')) - s.w) >= 40) {
      load(f, id, s);
    }
    if (focus) t.focus();
    if (list.scrollWidth > list.clientWidth) {
      var l = t.offsetLeft - list.offsetLeft, r = l + t.offsetWidth;
      if (l < list.scrollLeft + 24) list.scrollLeft = l - 24;
      else if (r > list.scrollLeft + list.clientWidth - 32) list.scrollLeft = r - list.clientWidth + 32;
    }
  }

  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { if (i !== cur) show(i); });
  });
  list.addEventListener('keydown', function (e) {
    var n = tabs.length, i = cur < 0 ? 0 : cur, j = null;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = (i + 1) % n;
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = (i - 1 + n) % n;
    else if (e.key === 'Home') j = 0;
    else if (e.key === 'End') j = n - 1;
    if (j !== null) { e.preventDefault(); show(j, true); }
  });

  // keep the chart matched to the frame when the window width changes (not on phone scroll)
  var timer;
  window.addEventListener('resize', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { if (cur >= 0) show(cur); }, 250);
  });

  function start() { if (cur < 0) show(0); }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (en) {
      if (en[0].isIntersecting) { io.disconnect(); start(); }
    }, { rootMargin: '600px 0px' });
    io.observe(panel);
  } else {
    start();
  }
})();
