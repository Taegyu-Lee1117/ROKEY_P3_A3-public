const slides = [...document.querySelectorAll('.slide')];
let current = 0;

function show(n) {
  current = Math.max(0, Math.min(slides.length - 1, n));
  slides.forEach((slide, i) => slide.classList.toggle('active', i === current));
  document.querySelector('#counter').textContent = (current + 1) + ' / ' + slides.length;
  history.replaceState(null, '', '#' + (current + 1));
}

function fromHash() {
  show((parseInt(location.hash.slice(1), 10) || 1) - 1);
}

function fit() {
  document.documentElement.style.setProperty('--scale', Math.min(innerWidth / 1280, (innerHeight - 38) / 720));
}

const toggleNotes = () => document.body.classList.toggle('show-notes');
document.querySelector('#prev').onclick = () => show(current - 1);
document.querySelector('#next').onclick = () => show(current + 1);
document.querySelector('#notes').onclick = toggleNotes;
document.querySelector('#full').onclick = () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen();
};
addEventListener('keydown', e => {
  if (['ArrowRight', 'PageDown', ' '].includes(e.key)) { e.preventDefault(); show(current + 1); }
  if (['ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); show(current - 1); }
  if (e.key === 'Home') show(0);
  if (e.key === 'End') show(slides.length - 1);
  if (e.key.toLowerCase() === 'n') toggleNotes();
});
addEventListener('hashchange', fromHash);
addEventListener('resize', fit);
fromHash();
fit();
