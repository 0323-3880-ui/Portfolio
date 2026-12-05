(() => {
    const carousel = document.querySelector("[data-featured-carousel]");
    const track = document.querySelector("[data-featured-track]");
    const previous = document.querySelector("[data-featured-previous]");
    const next = document.querySelector("[data-featured-next]");

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const desktop = window.matchMedia("(min-width: 851px) and (hover: hover) and (pointer: fine)");
    const main = document.querySelector(".home-page main");
    const panels = [...document.querySelectorAll(".home-page .home-panel")];

    function scrollAmount() {
        const firstCard = track.firstElementChild;
        if (!firstCard) return carousel.clientWidth;
        const styles = window.getComputedStyle(track);
        return firstCard.getBoundingClientRect().width + Number.parseFloat(styles.columnGap || styles.gap || 0);
    }

    function updateControls() {
        const maxScroll = carousel.scrollWidth - carousel.clientWidth;
        previous.disabled = carousel.scrollLeft <= 2;
        next.disabled = carousel.scrollLeft >= maxScroll - 2;
        const hasOverflow = maxScroll > 4;
        previous.hidden = !hasOverflow;
        next.hidden = !hasOverflow;
    }

    function move(direction) {
        carousel.scrollBy({
            left: direction * scrollAmount(),
            behavior: reduceMotion.matches ? "auto" : "smooth",
        });
    }

    if (carousel && track && previous && next) {
        previous.addEventListener("click", () => move(-1));
        next.addEventListener("click", () => move(1));
        carousel.addEventListener("scroll", () => window.requestAnimationFrame(updateControls), { passive: true });
        window.addEventListener("resize", updateControls, { passive: true });
        updateControls();
    }

    // A mouse-wheel gesture advances the layered homepage by roughly half a
    // viewport, making the panels feel deliberate without affecting touch.
    let wheelLocked = false;
    let scrollTimer;
    window.addEventListener("wheel", (event) => {
        if (!desktop.matches || reduceMotion.matches || event.ctrlKey || !event.deltaY) return;
        if (event.target.closest("[data-featured-carousel]")) return;
        if (wheelLocked) {
            event.preventDefault();
            return;
        }

        wheelLocked = true;
        event.preventDefault();
        document.body.classList.add("is-home-scrolling");
        window.scrollBy({
            top: Math.sign(event.deltaY) * window.innerHeight * 0.5,
            behavior: "smooth",
        });

        window.clearTimeout(scrollTimer);
        scrollTimer = window.setTimeout(() => {
            wheelLocked = false;
            document.body.classList.remove("is-home-scrolling");
        }, 430);
    }, { passive: false });

    // Home uses a true stacked-panel transition on desktop. Scrolling changes
    // the panels' vertical position, so each new page travels upward and fully
    // covers the page beneath it instead of reading like a long document.
    function updateLayeredPanels() {
        if (!main || !panels.length) return;

        if (!desktop.matches || reduceMotion.matches) {
            main.style.removeProperty("height");
            panels.forEach((panel) => panel.style.removeProperty("transform"));
            return;
        }

        const headerHeight = document.querySelector(".site-header")?.offsetHeight || 0;
        const panelHeight = Math.max(window.innerHeight - headerHeight, 1);
        const progress = Math.min(Math.max(window.scrollY / panelHeight, 0), panels.length - 1);

        main.style.height = `${panelHeight * panels.length}px`;
        panels.forEach((panel, index) => {
            const offset = Math.max(index - progress, 0) * 100;
            panel.style.transform = `translate3d(0, ${offset}%, 0)`;
        });
    }

    window.addEventListener("scroll", () => window.requestAnimationFrame(updateLayeredPanels), { passive: true });
    window.addEventListener("resize", updateLayeredPanels, { passive: true });
    desktop.addEventListener("change", updateLayeredPanels);
    reduceMotion.addEventListener("change", updateLayeredPanels);
    updateLayeredPanels();
})();
