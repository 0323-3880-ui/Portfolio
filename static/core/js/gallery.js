(() => {
    const gallery = document.querySelector("[data-gallery]");
    const dialog = document.querySelector("[data-gallery-dialog]");
    if (!gallery || !dialog) return;

    const items = [...gallery.querySelectorAll("[data-gallery-item]")];
    const image = dialog.querySelector("[data-gallery-active-image]");
    const title = dialog.querySelector("[data-gallery-title]");
    const description = dialog.querySelector("[data-gallery-description]");
    const counter = dialog.querySelector("[data-gallery-count]");
    const previous = dialog.querySelector("[data-gallery-previous]");
    const next = dialog.querySelector("[data-gallery-next]");
    const close = dialog.querySelector("[data-gallery-close]");
    let activeIndex = 0;

    function show(index) {
        activeIndex = (index + items.length) % items.length;
        const item = items[activeIndex];
        image.src = item.dataset.src;
        image.alt = item.dataset.alt;
        title.textContent = item.dataset.title;
        description.textContent = item.dataset.description;
        counter.textContent = `Screen ${String(activeIndex + 1).padStart(2, "0")} / ${String(items.length).padStart(2, "0")}`;
        previous.disabled = items.length === 1;
        next.disabled = items.length === 1;
    }

    items.forEach((item, index) => item.addEventListener("click", () => {
        show(index);
        dialog.showModal();
        close.focus();
    }));
    previous.addEventListener("click", () => show(activeIndex - 1));
    next.addEventListener("click", () => show(activeIndex + 1));
    close.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (event) => {
        if (event.target === dialog) dialog.close();
    });
    document.addEventListener("keydown", (event) => {
        if (!dialog.open) return;
        if (event.key === "ArrowLeft") { event.preventDefault(); show(activeIndex - 1); }
        if (event.key === "ArrowRight") { event.preventDefault(); show(activeIndex + 1); }
    });
})();
