/* JoeSun Editorial Blog Template — Progressive Enhancement JS (zero dependencies) */
(() => {
  "use strict";

  // 1. Mobile Navigation Drawer (accessible keyboard & Escape support)
  const navToggle = document.querySelector("[data-nav-toggle]");
  const drawer = document.querySelector("[data-mobile-drawer]");
  if (navToggle && drawer) {
    const setOpen = (open) => {
      navToggle.setAttribute("aria-expanded", String(open));
      drawer.classList.toggle("is-open", open);
      document.body.style.overflow = open ? "hidden" : "";
    };
    navToggle.addEventListener("click", () => {
      const isOpen = navToggle.getAttribute("aria-expanded") === "true";
      setOpen(!isOpen);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && drawer.classList.contains("is-open")) {
        setOpen(false);
        navToggle.focus();
      }
    });
    drawer.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setOpen(false));
    });
  }

  // 2. Journal Tag Filter & Live Search (URL-synced ?tag=...)
  const journalRoot = document.querySelector("[data-journal-root]");
  if (journalRoot) {
    const pills = Array.from(journalRoot.querySelectorAll("[data-filter-tag]"));
    const cards = Array.from(journalRoot.querySelectorAll("[data-article-card]"));
    const searchInput = journalRoot.querySelector("[data-journal-search]");
    const statusEl = journalRoot.querySelector("[data-journal-status]");
    const emptyEl = journalRoot.querySelector("[data-journal-empty]");
    const resetBtn = journalRoot.querySelector("[data-journal-reset]");

    let activeTag = new URLSearchParams(window.location.search).get("tag") || "all";
    let query = "";

    const applyFilters = () => {
      const q = query.trim().toLowerCase();
      let visibleCount = 0;

      cards.forEach((card) => {
        const tags = (card.getAttribute("data-tags") || "").toLowerCase().split(",").filter(Boolean);
        const hay = (card.getAttribute("data-search") || "").toLowerCase();
        const tagMatch = activeTag === "all" || tags.includes(activeTag.toLowerCase());
        const queryMatch = !q || hay.includes(q);
        const show = tagMatch && queryMatch;
        card.hidden = !show;
        if (show) visibleCount += 1;
      });

      pills.forEach((p) => {
        const val = p.getAttribute("data-filter-tag") || "all";
        p.setAttribute("aria-pressed", String(val.toLowerCase() === activeTag.toLowerCase()));
      });

      if (statusEl) {
        statusEl.textContent =
          activeTag === "all" && !q
            ? `Showing all ${visibleCount} articles`
            : `Showing ${visibleCount} of ${cards.length} articles`;
      }
      if (emptyEl) {
        emptyEl.hidden = visibleCount > 0;
      }
    };

    pills.forEach((pill) => {
      pill.addEventListener("click", () => {
        activeTag = pill.getAttribute("data-filter-tag") || "all";
        const url = new URL(window.location.href);
        if (activeTag === "all") url.searchParams.delete("tag");
        else url.searchParams.set("tag", activeTag);
        window.history.replaceState({}, "", url.toString());
        applyFilters();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", () => {
        query = searchInput.value;
        applyFilters();
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        activeTag = "all";
        query = "";
        if (searchInput) searchInput.value = "";
        const url = new URL(window.location.href);
        url.searchParams.delete("tag");
        window.history.replaceState({}, "", url.toString());
        applyFilters();
      });
    }

    applyFilters();
  }

  // 3. Article Reading Progress Bar
  const progressBar = document.querySelector("[data-reading-progress]");
  const articleEl = document.querySelector("[data-article-body]");
  if (progressBar && articleEl) {
    const updateProgress = () => {
      const rect = articleEl.getBoundingClientRect();
      const total = Math.max(1, articleEl.offsetHeight - window.innerHeight * 0.6);
      const passed = Math.min(total, Math.max(0, -rect.top + window.innerHeight * 0.15));
      progressBar.style.width = `${(passed / total) * 100}%`;
    };
    window.addEventListener("scroll", updateProgress, { passive: true });
    window.addEventListener("resize", updateProgress, { passive: true });
    updateProgress();
  }

  // 4. Article TOC Scroll-Spy
  const tocLinks = Array.from(document.querySelectorAll("[data-toc-link]"));
  if (tocLinks.length > 0 && "IntersectionObserver" in window) {
    const idToLink = new Map();
    const headings = [];
    tocLinks.forEach((link) => {
      const id = (link.getAttribute("href") || "").replace(/^#/, "");
      const h = id ? document.getElementById(id) : null;
      if (h) {
        idToLink.set(id, link);
        headings.push(h);
      }
    });

    const setActive = (id) => {
      tocLinks.forEach((l) => l.classList.remove("is-active"));
      const target = idToLink.get(id);
      if (target) target.classList.add("is-active");
    };

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setActive(entry.target.id);
            break;
          }
        }
      },
      { rootMargin: "-80px 0px -65% 0px", threshold: 0 }
    );
    headings.forEach((h) => observer.observe(h));
    if (headings[0]) setActive(headings[0].id);
  }

  // 5. Code Block Copy Buttons
  document.querySelectorAll("[data-copy-code]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const pre = btn.closest(".code-block")?.querySelector("pre");
      if (!pre) return;
      try {
        await navigator.clipboard.writeText(pre.textContent || "");
        const prev = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(() => {
          btn.textContent = prev || "Copy";
        }, 1600);
      } catch {
        btn.textContent = "Failed";
      }
    });
  });
})();
