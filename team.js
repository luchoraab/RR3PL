const teamSection = document.querySelector('.portal-team');

if (teamSection && 'IntersectionObserver' in window) {
  const teamObserver = new IntersectionObserver(([entry]) => {
    if (entry.isIntersecting && !document.documentElement.classList.contains('rr-preintro')) {
      teamSection.classList.add('is-visible');
      teamObserver.disconnect();
    }
  }, { threshold: 0.08 });

  teamObserver.observe(teamSection);
  const intro = document.querySelector('#introScene');
  if (intro && document.documentElement.classList.contains('rr-preintro')) {
    const introObserver = new MutationObserver(() => {
      if (document.documentElement.classList.contains('rr-preintro')) return;
      introObserver.disconnect();
      teamObserver.unobserve(teamSection);
      teamObserver.observe(teamSection);
    });
    introObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
  }
}

// Keep the clean, crawlable profile URL while preserving the existing transition.
for (const link of document.querySelectorAll('[data-profile-intro]')) {
  link.addEventListener('click', (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    try { sessionStorage.setItem('rr_profile_intro', '1'); } catch {}
  });
}
