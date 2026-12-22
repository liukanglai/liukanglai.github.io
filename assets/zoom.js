(() => {
    const dialog = document.createElement("dialog");
    if (!dialog.showModal) return;

    const skip = [
        "a, button, [role=button], [role=link], [usemap], [aria-hidden=true]",
        "math, mjx-container, .katex, .MathJax, .math, .formula, .mermaid",
        ".icon, .emoji, .avatar, [class*=icon-], [class*=-icon], img[src*='/icons/']",
    ].join(", ");
    const images = Array.from(document.querySelectorAll(".post-content img[src]"))
        .filter(img => !img.closest(skip));
    if (!images.length) return;

    const preview = document.createElement("img");
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "×";
    close.setAttribute("aria-label", "关闭大图");
    dialog.className = "image-zoom";
    dialog.setAttribute("aria-label", "图片预览");
    dialog.append(close, preview);
    document.body.append(dialog);

    dialog.addEventListener("click", event => {
        if (event.target === dialog || event.target === close) dialog.close();
    });
    dialog.addEventListener("close", () => {
        if (dialog.open) return;
        document.documentElement.classList.remove("image-zoom-open");
        preview.removeAttribute("src");
    });

    for (const img of images) {
        img.classList.add("zoomable");
        img.tabIndex = 0;
        img.setAttribute("role", "button");
        img.setAttribute("aria-haspopup", "dialog");
        img.setAttribute("aria-label", img.alt ? `放大图片：${img.alt}` : "放大图片");
        img.addEventListener("click", () => {
            preview.src = img.currentSrc || img.src;
            preview.alt = img.alt;
            // Small images may already be shown at their intrinsic width.
            preview.width = Math.max(img.naturalWidth, Math.round(img.clientWidth * 1.5));
            // Native dialog restores focus to the element active at showModal().
            img.focus({ preventScroll: true });
            dialog.showModal();
            dialog.scrollTo(0, 0);
            document.documentElement.classList.add("image-zoom-open");
        });
        img.addEventListener("keydown", event => {
            if (event.key !== "Enter" && event.key !== " ") return;
            event.preventDefault();
        });
        // Wait for release so the same Enter cannot activate the close button.
        img.addEventListener("keyup", event => {
            if (event.key === "Enter" || event.key === " ") img.click();
        });
    }
})();
