{
  // Maps page: filter by theme and place. Everything is visible without it.
  const cards = [...document.querySelectorAll('.gallery li')];
  const picks = [...document.querySelectorAll('[data-pick]')];
  const on = { theme: '', place: '' };
  const plain = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const box = document.getElementById('search');
  let words = [];
  const apply = () => {
    for (const c of cards) c.hidden = !!((words.length && !words.every(w => plain(c.dataset.find || '').includes(w))) || (on.theme && c.dataset.theme !== on.theme) || (on.place && c.dataset.place !== on.place));
    for (const p of picks) p.setAttribute('aria-pressed', String(p.dataset.value === on[p.dataset.pick]));
    const shown = cards.filter(c => !c.hidden), n = shown.length, later = shown.filter(c => c.querySelector('.later')).length;
    const out = document.getElementById('shown');
    if (out) out.textContent = (n === 1 ? '1 map' : `${n} maps`) + (later ? `, ${later} still to come` : '');
  };
  const pick = p => { const k = p.dataset.pick; on[k] = on[k] === p.dataset.value ? '' : p.dataset.value; apply(); };
  for (const p of picks) {
    p.addEventListener('click', () => pick(p));
    if (p.tagName !== 'BUTTON') p.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(p); } });
  }
  box?.addEventListener('input', () => { words = plain(box.value).split(/\s+/).filter(Boolean); apply(); });
  if (picks.length) apply();

  // Copy buttons on the citation.
  for (const b of document.querySelectorAll('[data-copy]')) b.addEventListener('click', async () => {
    const label = b.textContent;
    try { await navigator.clipboard.writeText(document.getElementById(b.dataset.copy).textContent); b.textContent = 'Copied'; }
    catch { b.textContent = 'Select the text to copy it'; }
    setTimeout(() => { b.textContent = label; }, 1800);
  });
}
