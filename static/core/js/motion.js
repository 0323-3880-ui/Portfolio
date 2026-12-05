(() => {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");
    const body = document.body;
    const root = document.documentElement;

    const revealSelector = [
        ".hero-portrait", ".hero-copy-wrap", ".page-intro-copy", ".intro-detail",
        ".section-heading", ".statement", ".card", ".profile-card",
        ".project-index-card", ".credential-card", ".two-column > *",
        ".project-detail-grid > *", ".gallery-card", ".empty-state",
    ].join(",");

    function enableReveals() {
        if (reduceMotion.matches || !("IntersectionObserver" in window)) return;

        const items = [...document.querySelectorAll(revealSelector)];
        if (!items.length) return;

        body.classList.add("motion-ready");
        items.forEach((item, index) => {
            item.classList.add("reveal");
            item.style.setProperty("--reveal-delay", `${Math.min(index % 5, 4) * 70}ms`);
        });

        const observer = new IntersectionObserver((entries, currentObserver) => {
            entries.forEach((entry) => {
                if (!entry.isIntersecting) return;
                entry.target.classList.add("is-visible");
                currentObserver.unobserve(entry.target);
            });
        }, { rootMargin: "0px 0px -9%", threshold: 0.12 });

        items.forEach((item) => observer.observe(item));
    }

    function updateScrollProgress() {
        const scrollable = document.documentElement.scrollHeight - window.innerHeight;
        const progress = scrollable > 0 ? Math.min(window.scrollY / scrollable, 1) : 0;
        root.style.setProperty("--scroll-progress", progress);
    }

    function addClickRipples() {
        const targets = document.querySelectorAll(".button, .hero-nav a, .gallery-card, .gallery-arrow, .gallery-close");
        targets.forEach((target) => {
            target.addEventListener("pointerdown", (event) => {
                if (reduceMotion.matches || event.pointerType === "keyboard") return;
                const rect = target.getBoundingClientRect();
                const ripple = document.createElement("span");
                ripple.className = "click-ripple";
                ripple.style.left = `${event.clientX - rect.left}px`;
                ripple.style.top = `${event.clientY - rect.top}px`;
                target.append(ripple);
                ripple.addEventListener("animationend", () => ripple.remove(), { once: true });
            });
        });
    }

    function enablePointerMotion() {
        if (reduceMotion.matches || !finePointer.matches) return;

        const glow = document.querySelector(".pointer-glow");
        const tiltItems = document.querySelectorAll(".project-index-card, .credential-card, .card, .gallery-card");
        let pointerX = window.innerWidth / 2;
        let pointerY = window.innerHeight / 2;
        let rafId = 0;

        function paintPointer() {
            root.style.setProperty("--pointer-x", `${pointerX}px`);
            root.style.setProperty("--pointer-y", `${pointerY}px`);
            glow?.classList.add("is-active");
            rafId = 0;
        }

        window.addEventListener("pointermove", (event) => {
            pointerX = event.clientX;
            pointerY = event.clientY;
            if (!rafId) rafId = window.requestAnimationFrame(paintPointer);
        }, { passive: true });

        tiltItems.forEach((item) => {
            item.addEventListener("pointermove", (event) => {
                const rect = item.getBoundingClientRect();
                const x = (event.clientX - rect.left) / rect.width - 0.5;
                const y = (event.clientY - rect.top) / rect.height - 0.5;
                item.style.setProperty("--tilt-x", `${(y * -2.8).toFixed(2)}deg`);
                item.style.setProperty("--tilt-y", `${(x * 2.8).toFixed(2)}deg`);
            });
            item.addEventListener("pointerleave", () => {
                item.style.removeProperty("--tilt-x");
                item.style.removeProperty("--tilt-y");
            });
        });
    }

    function initialise() {
        updateScrollProgress();
        enableReveals();
        addClickRipples();
        enablePointerMotion();
        window.addEventListener("scroll", updateScrollProgress, { passive: true });
        window.addEventListener("resize", updateScrollProgress, { passive: true });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialise, { once: true });
    } else {
        initialise();
    }
})();
