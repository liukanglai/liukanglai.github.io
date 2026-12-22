(() => {
    const content = document.querySelector(".post-single > .post-content");
    if (!content) return;

    const toc = document.querySelector(".post-single > details.toc");
    const inner = toc?.querySelector(".inner");
    const sections = [];
    for (const link of inner?.querySelectorAll('a[href^="#"]') || []) {
        const fragment = link.hash.slice(1);
        let heading = document.getElementById(fragment);
        if (!heading) {
            try {
                heading = document.getElementById(decodeURIComponent(fragment));
            } catch {
                continue;
            }
        }
        if (content.contains(heading)) sections.push({ link, heading });
    }

    const bar = document.createElement("div");
    bar.className = "reading-progress";
    bar.setAttribute("aria-hidden", "true");
    let docked = false;
    let inlineOpen, current;

    function highlight(last, refresh) {
        // Locate the last heading above the reading line without scanning the whole article.
        let low = 0, high = sections.length;
        while (!last && low < high) {
            const mid = Math.floor((low + high) / 2);
            if (sections[mid].heading.getBoundingClientRect().top <= 48) low = mid + 1;
            else high = mid;
        }
        const link = sections[last ? sections.length - 1 : Math.max(0, low - 1)].link;
        if (link === current && !refresh) return;
        current?.removeAttribute("aria-current");
        current = link;
        link.setAttribute("aria-current", "location");

        // Only scroll the directory, never the page or the focused element.
        const item = link.getBoundingClientRect();
        const box = inner.getBoundingClientRect();
        if (item.top < box.top || item.bottom > box.bottom) {
            inner.scrollTop += item.top - box.top - Math.max(0, (box.height - item.height) / 2);
        }
    }

    function layout() {
        const rect = content.getBoundingClientRect();
        const long = rect.height > window.innerHeight;
        if (long && !bar.isConnected) document.body.append(bar);
        if (!long) bar.remove();

        const room = document.documentElement.clientWidth - rect.right - 40;
        const wide = long && sections.length > 0 && room >= 192 && window.innerHeight >= 400;
        if (wide) {
            toc.style.setProperty("--reading-width", `${Math.min(room, 288)}px`);
            if (!docked) {
                inlineOpen = toc.open;
                toc.classList.add("reading-sidebar");
                toc.open = true;
            }
        } else if (docked) {
            current?.removeAttribute("aria-current");
            current = null;
            toc.open = inlineOpen;
            toc.classList.remove("reading-sidebar");
            toc.style.removeProperty("--reading-width");
        }
        docked = wide;
        schedule();
    }

    let frame, refresh = false;
    function schedule(event) {
        if (event?.type !== "scroll") refresh = true;
        if (frame) return;
        frame = requestAnimationFrame(() => {
            frame = null;
            if (!bar.isConnected) return;
            const remaining = content.getBoundingClientRect().bottom - window.innerHeight;
            const y = Math.max(0, window.scrollY);
            const progress = remaining <= 0 ? 1 : y / (y + remaining);
            bar.style.transform = `scaleX(${progress})`;
            if (docked && toc.open) {
                highlight(y + window.innerHeight >= document.documentElement.scrollHeight - 1, refresh);
            }
            refresh = false;
        });
    }

    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", layout);
    window.addEventListener("pageshow", layout);
    toc?.addEventListener("toggle", schedule);
    const observer = new ResizeObserver(layout);
    observer.observe(content);
    if (inner) observer.observe(inner);
    layout();
})();
