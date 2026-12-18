(() => {
  const deck = document.getElementById('deck');
  const slides = Array.from(deck.querySelectorAll('.slide'));
  const notesPanel = document.getElementById('notes-panel');
  const mascot = document.getElementById('mascot');
  const mascotBubble = document.getElementById('mascot-bubble');

  let cur = 0;
  let inGrid = false;

  function scale() {
    if (inGrid) { deck.style.transform = ''; return; }
    const s = Math.min(window.innerWidth / 1280, window.innerHeight / 720);
    deck.style.transform = `scale(${s})`;
  }
  window.addEventListener('resize', scale);
  scale();

  function animateCounters(slide) {
    if (!slide) return;
    slide.querySelectorAll('[data-count]').forEach((el) => {
      if (el.dataset.done === '1') return;
      const target = parseInt(el.dataset.count, 10);
      if (isNaN(target)) return;
      el.dataset.done = '1';
      const start = performance.now(), dur = 900;
      function tick(now) {
        const p = Math.min(1, (now - start) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased).toLocaleString('ru-RU');
        if (p < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    });
  }
  function resetCounters(slide) {
    if (!slide) return;
    slide.querySelectorAll('[data-count]').forEach((el) => {
      el.textContent = '0';
      el.dataset.done = '';
    });
  }

  function show(i) {
    i = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach((s, idx) => {
      const active = idx === i;
      s.classList.toggle('is-active', active);
      if (active) {
        void s.offsetWidth;
        resetCounters(s);
        animateCounters(s);
      }
    });
    cur = i;
    updateNotes();
    if (typeof mascotDrop === 'function') mascotDrop();
  }
  const next = () => show(cur + 1);
  const prev = () => show(cur - 1);

  function updateNotes() {
    if (!notesPanel) return;
    const aside = slides[cur].querySelector('aside.notes');
    notesPanel.innerHTML = aside ? aside.innerHTML : '';
  }

  const mascotPhrases = [
    '+299 ₽ в копилку!',
    'Подписка отменена — деньги спасены!',
    'Ещё месяц без лишних списаний!',
    '119 984 ₽/год — реально!',
    'Монетка в банку — бюджет в порядке!',
    'Спонсор = ещё больше спасённых монет!',
  ];
  let phraseIdx = 0;
  let mascotTalkTimer = null;
  let mascotAutoId = null;

  function mascotDrop() {
    if (!mascot) return;
    mascot.classList.remove('is-dropping');
    void mascot.offsetWidth;
    mascot.classList.add('is-dropping');

    phraseIdx = (phraseIdx + 1) % mascotPhrases.length;
    if (mascotBubble) mascotBubble.textContent = mascotPhrases[phraseIdx];

    mascot.classList.add('is-talking');
    clearTimeout(mascotTalkTimer);
    mascotTalkTimer = setTimeout(() => {
      mascot.classList.remove('is-talking');
      mascot.classList.remove('is-dropping');
    }, 1400);
  }

  function startMascotAuto() {
    if (!mascot || mascotAutoId) return;
    setTimeout(mascotDrop, 900);
    mascotAutoId = setInterval(() => {
      if (inGrid) return;
      if (document.hidden) return;
      if (window.matchMedia && window.matchMedia('print').matches) return;
      mascotDrop();
    }, 3200);
  }

  function stopMascotAuto() {
    if (mascotAutoId) {
      clearInterval(mascotAutoId);
      mascotAutoId = null;
    }
    if (mascot) mascot.classList.remove('is-talking', 'is-dropping');
  }

  if (mascot) mascot.addEventListener('click', mascotDrop);
  startMascotAuto();
  window.addEventListener('beforeprint', stopMascotAuto);
  window.addEventListener('afterprint', startMascotAuto);

  document.getElementById('btn-next').onclick = next;
  document.getElementById('btn-prev').onclick = prev;
  document.getElementById('btn-notes').onclick = () =>
    notesPanel.classList.toggle('is-open');
  document.getElementById('btn-replay').onclick = () => show(cur);
  document.getElementById('btn-fs').onclick = () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen();
    else document.exitFullscreen();
  };
  document.getElementById('btn-pdf').onclick = () => window.print();
  document.getElementById('btn-grid').onclick = toggleGrid;

  function toggleGrid() {
    inGrid = !inGrid;
    document.body.classList.toggle('grid-view', inGrid);
    if (inGrid) {
      slides.forEach((s) => {
        s.classList.add('is-active');
        s.addEventListener('click', onGridClick);
      });
    } else {
      slides.forEach((s) => {
        s.classList.remove('is-active');
        s.removeEventListener('click', onGridClick);
      });
      show(cur);
    }
    scale();
  }
  function onGridClick(e) {
    const idx = slides.indexOf(e.currentTarget);
    if (idx >= 0) {
      inGrid = false;
      document.body.classList.remove('grid-view');
      slides.forEach((s) => {
        s.classList.remove('is-active');
        s.removeEventListener('click', onGridClick);
      });
      scale();
      show(idx);
    }
  }

  document.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
    const k = e.key.toLowerCase();

    if (['arrowright', ' ', 'pagedown'].includes(k) || e.key === ' ') {
      e.preventDefault();
      next();
    } else if (['arrowleft', 'pageup'].includes(k)) {
      e.preventDefault();
      prev();
    } else if (k === 's' || k === 'ы') {
      notesPanel.classList.toggle('is-open');
    } else if (k === 'o' || k === 'щ') {
      toggleGrid();
    } else if (k === 'f' || k === 'а') {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen();
      else document.exitFullscreen();
    } else if (k === 'p' || k === 'з') {
      window.print();
    } else if (k === 'r' || k === 'к') {
      show(cur);
    } else if (k === 'm' || k === 'ь') {
      mascotDrop();
    } else if (e.key === 'Escape') {
      if (inGrid) toggleGrid();
      if (notesPanel.classList.contains('is-open')) notesPanel.classList.remove('is-open');
    } else if (e.key === 'Home') {
      show(0);
    } else if (e.key === 'End') {
      show(slides.length - 1);
    }
  });

  show(0);
})();