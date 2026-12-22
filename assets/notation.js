const article = document.querySelector(".post-content");

if (article && window.renderMathInElement && window.katex) {
  renderMathInElement(article, {
    delimiters: [
      { left: "$$", right: "$$", display: true },
      { left: "$", right: "$", display: false },
    ],
    ignoredClasses: ["diagram-source"],
    // Goldmark converts the escaped delimiter example \$...$ to $…$.
    preProcess: tex => tex === "…" ? String.raw`\text{\$…\$}` : tex,
    trust: false,
    throwOnError: true,
  });
}

async function drawDiagrams() {
  mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "default" });
  for (const [i, source] of article.querySelectorAll(".diagram-source").entries()) {
    try {
      const { svg } = await mermaid.render(`post-diagram-${i}`, source.textContent);
      const figure = document.createElement("div");
      figure.className = "diagram";
      figure.innerHTML = svg;
      source.replaceWith(figure);
    } catch {
      // Keep the original text readable if the diagram is incomplete.
      document.getElementById(`dpost-diagram-${i}`)?.remove();
    }
  }
}

if (article && window.mermaid) drawDiagrams();
