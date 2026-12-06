(() => {
    function initialiseProjectImageToggle() {
        const category = document.getElementById("id_category");
        if (!category) return;

        const imageInline = [...document.querySelectorAll(".inline-group")].find((group) =>
            /project images?/i.test(group.querySelector("h2")?.textContent || ""),
        );
        if (!imageInline) return;

        const update = () => {
            const isVideoProject = category.value === "video-editing";
            imageInline.hidden = isVideoProject;
            imageInline.setAttribute("aria-hidden", String(isVideoProject));
        };

        category.addEventListener("change", update);
        update();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialiseProjectImageToggle, { once: true });
    } else {
        initialiseProjectImageToggle();
    }
})();
