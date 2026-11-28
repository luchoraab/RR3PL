const gallery = document.querySelector('.gallery');
const controls = document.querySelector('.gallery-controls');
const filters = document.querySelector('.gallery-filters');
const allSlides = [...gallery.querySelectorAll('img, video')];
const playback = controls.querySelector('.gallery-play');
const caption = document.querySelector('.gallery-caption');
const counter = controls.querySelector('.gallery-count');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
let slides = allSlides;
let current = 0;
let visible = false;
let playing = false;
let timer;

function show(index) {
  if (slides[current] instanceof HTMLVideoElement) slides[current].pause();
  slides[current].classList.remove('current');
  slides[current].setAttribute('aria-hidden', 'true');
  current = (index + slides.length) % slides.length;
  slides[current].classList.add('current');
  slides[current].removeAttribute('aria-hidden');
  caption.textContent = slides[current].dataset.caption || slides[current].getAttribute('alt') || slides[current].getAttribute('aria-label');
  caption.hidden = false;
  counter.textContent = `${current + 1} / ${slides.length}`;
}

gallery.addEventListener('play', () => {
  playing = false;
  schedule();
}, true);

function schedule() {
  clearInterval(timer);
  playback.textContent = playing ? 'Pausar' : 'Reproducir';
  if (playing && visible && !document.hidden) {
    timer = setInterval(() => show(current + 1), 5500);
  }
}

slides.forEach(slide => slide.setAttribute('aria-hidden', 'true'));
show(0);
gallery.classList.add('carousel');
controls.hidden = false;
filters.hidden = false;

filters.addEventListener('click', event => {
  const button = event.target.closest('[data-filter]');
  if (!button) return;
  const filter = button.dataset.filter;
  if (slides[current] instanceof HTMLVideoElement) slides[current].pause();
  slides[current].classList.remove('current');
  slides[current].setAttribute('aria-hidden', 'true');
  slides = filter === 'all' ? allSlides : allSlides.filter(slide => slide.dataset.category === filter);
  current = 0;
  filters.querySelectorAll('button').forEach(option => {
    option.setAttribute('aria-pressed', String(option === button));
  });
  show(0);
  schedule();
});

controls.addEventListener('click', event => {
  const step = event.target.dataset.step;
  if (step) {
    playing = false;
    show(current + Number(step));
  }
  if (event.target === playback) playing = !playing;
  schedule();
});

let swipeStart;
gallery.addEventListener('pointerdown', event => {
  swipeStart = event.pointerType === 'touch' && event.target instanceof HTMLImageElement
    ? { x: event.clientX, y: event.clientY } : undefined;
});
gallery.addEventListener('pointercancel', () => { swipeStart = undefined; });
gallery.addEventListener('pointerup', event => {
  if (!swipeStart) return;
  const dx = event.clientX - swipeStart.x;
  const dy = event.clientY - swipeStart.y;
  swipeStart = undefined;
  if (Math.abs(dx) < 48 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
  playing = false;
  show(current + (dx < 0 ? 1 : -1));
  schedule();
});

motion.addEventListener('change', () => {
  if (motion.matches) playing = false;
  schedule();
});
document.addEventListener('visibilitychange', schedule);
new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  schedule();
}, { threshold: .3 }).observe(gallery);
