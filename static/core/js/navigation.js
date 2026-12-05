(() => {
    const body = document.body;
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let ticking = false;

    function updateNavigation() {
        const currentY = window.scrollY;
        const hasScrolled = currentY > 28;
        body.classList.toggle("is-scrolled", hasScrolled);
        // Keep the primary navbar visible. The compact navigation can still be
        // used as an additional quick-jump control after the visitor scrolls.
        body.classList.remove("is-header-hidden");
        ticking = false;
    }

    window.addEventListener("scroll", () => {
        if (!ticking) {
            window.requestAnimationFrame(updateNavigation);
            ticking = true;
        }
    }, { passive: true });

    reduceMotion.addEventListener("change", updateNavigation);
    updateNavigation();
})();
