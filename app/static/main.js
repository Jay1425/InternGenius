// General site scripts

// Count-up animation for stats
function animateCount(el) {
	const target = parseInt(el.getAttribute('data-target'), 10);
	const duration = 1400; // ms
	const start = performance.now();
	function frame(now) {
		const progress = Math.min((now - start) / duration, 1);
		const eased = 1 - Math.pow(1 - progress, 3); // easeOutCubic
		el.textContent = Math.floor(eased * target).toLocaleString();
		if (progress < 1) requestAnimationFrame(frame);
	}
	requestAnimationFrame(frame);
}

document.addEventListener('DOMContentLoaded', () => {
	const counters = document.querySelectorAll('.count-up');
	if (!('IntersectionObserver' in window)) {
		counters.forEach(animateCount);
		// Fallback: reveal everything immediately
		document.querySelectorAll('.reveal').forEach(el => el.classList.add('in-view'));
		return;
	}
	const observer = new IntersectionObserver((entries, obs) => {
		entries.forEach(entry => {
			if (entry.isIntersecting) {
				animateCount(entry.target);
				obs.unobserve(entry.target);
			}
		});
	}, { threshold: 0.4 });
	counters.forEach(c => observer.observe(c));

	// Scroll reveal for elements with .reveal
	const revealEls = document.querySelectorAll('.reveal');
	const revealObserver = new IntersectionObserver((entries, ro) => {
		entries.forEach(entry => {
			if (entry.isIntersecting) {
				const el = entry.target;
				el.classList.add('in-view');
				// Optional stagger for immediate children with [data-reveal-child]
				const children = el.querySelectorAll(':scope > [data-reveal-child]');
				children.forEach((child, idx) => {
					child.style.transitionDelay = (idx * 90) + 'ms';
					child.classList.add('in-view');
				});
				ro.unobserve(el);
			}
		});
	}, { threshold: 0.15 });
	revealEls.forEach(el => revealObserver.observe(el));
});
