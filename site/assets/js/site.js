(function () {
  const lightboxDialog = document.getElementById("lightbox-dialog");
  const lightboxImg = document.getElementById("lightbox-img");
  const lightboxCaption = document.getElementById("lightbox-caption");
  const lightboxClose = document.getElementById("lightbox-close");

  if (lightboxDialog && lightboxImg && lightboxCaption && lightboxClose) {
    const triggers = Array.from(document.querySelectorAll("[data-open-lightbox]"));
    const prevBtn = document.getElementById("lightbox-prev");
    const nextBtn = document.getElementById("lightbox-next");
    let currentIndex = -1;
    let lastTrigger = null;

    function showWorkAt(index) {
      if (!triggers.length) return;
      currentIndex = (index + triggers.length) % triggers.length;
      const btn = triggers[currentIndex];
      const src = btn.getAttribute("data-img-src") || "";
      const caption = btn.getAttribute("data-img-caption") || "";
      lightboxImg.src = src;
      lightboxImg.alt = caption;
      lightboxCaption.textContent = caption;
    }

    triggers.forEach((btn, idx) => {
      btn.addEventListener("click", () => {
        currentIndex = idx;
        lastTrigger = btn;
        showWorkAt(currentIndex);
        if (typeof lightboxDialog.showModal === "function" && !lightboxDialog.open) {
          lightboxDialog.showModal();
        }
      });
    });

    if (prevBtn) {
      prevBtn.addEventListener("click", () => {
        if (currentIndex !== -1) showWorkAt(currentIndex - 1);
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        if (currentIndex !== -1) showWorkAt(currentIndex + 1);
      });
    }

    lightboxDialog.addEventListener("keydown", (event) => {
      if (!lightboxDialog.open) return;

      if (event.key === "ArrowLeft") {
        event.preventDefault();
        if (currentIndex !== -1) showWorkAt(currentIndex - 1);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        if (currentIndex !== -1) showWorkAt(currentIndex + 1);
      } else if (event.key === "Escape") {
        event.preventDefault();
        lightboxDialog.close();
      }
    });

    lightboxClose.addEventListener("click", () => lightboxDialog.close());

    lightboxDialog.addEventListener("click", (event) => {
      if (event.target === lightboxDialog) lightboxDialog.close();
    });

    lightboxDialog.addEventListener("close", () => {
      if (lastTrigger && typeof lastTrigger.focus === "function") {
        lastTrigger.focus();
      }
      lastTrigger = null;
    });
  }

  const contactDialog = document.getElementById("contact-dialog");
  const contactClose = document.getElementById("contact-close");
  const mobileNavToggle = document.querySelector(".nav-toggle");
  const mobileNav = document.getElementById("mobile-nav");
  let closeMobileNav = () => {};

  if (mobileNavToggle && mobileNav) {
    const toggleLabel = mobileNavToggle.querySelector(".sr-only");
    const openLabel = mobileNavToggle.dataset.openLabel || "";
    const closeLabel = mobileNavToggle.dataset.closeLabel || "";

    function setMobileNavOpen(isOpen) {
      mobileNavToggle.setAttribute("aria-expanded", String(isOpen));
      mobileNav.hidden = !isOpen;
      if (toggleLabel) {
        toggleLabel.textContent = isOpen ? closeLabel : openLabel;
      }
    }

    closeMobileNav = () => setMobileNavOpen(false);
    setMobileNavOpen(false);

    mobileNavToggle.addEventListener("click", () => {
      const isOpen = mobileNavToggle.getAttribute("aria-expanded") === "true";
      setMobileNavOpen(!isOpen);
    });

    document.addEventListener("keydown", (event) => {
      if (
        event.key === "Escape" &&
        mobileNavToggle.getAttribute("aria-expanded") === "true"
      ) {
        closeMobileNav();
        mobileNavToggle.focus();
      }
    });

    mobileNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", closeMobileNav);
    });
  }

  document.querySelectorAll("[data-open-contact]").forEach((btn) => {
    btn.addEventListener("click", () => {
      closeMobileNav();
      if (contactDialog && typeof contactDialog.showModal === "function") {
        contactDialog.showModal();
      }
    });
  });

  if (contactClose && contactDialog) {
    contactClose.addEventListener("click", () => contactDialog.close());
    contactDialog.addEventListener("click", (event) => {
      if (event.target === contactDialog) contactDialog.close();
    });
  }

  const currentPath = window.location.pathname.replace(/\/+$/, "") || "/";
  document.querySelectorAll(".site-nav a").forEach((link) => {
    const hrefPath = new URL(link.href).pathname.replace(/\/+$/, "") || "/";
    if (hrefPath === currentPath) {
      link.setAttribute("aria-current", "page");
    }
  });
})();

document.addEventListener("click", (event) => {
  const toggle = event.target.closest(".art-present-card__toggle");
  if (!toggle) return;

  const card = toggle.closest(".art-present-card");
  if (!card) return;

  const isOpen = card.classList.toggle("is-open");
  toggle.setAttribute("aria-expanded", String(isOpen));
});


  (() => {
    const STORAGE_KEY = "scappae_lang";
    const currentLang = document.body.dataset.lang;
    const pageId = document.body.dataset.pageId;
    const langUrls = Object.fromEntries(
      Array.from(document.querySelectorAll("[data-lang-choice]"), (link) => [
        link.dataset.langChoice,
        link.getAttribute("href"),
      ]),
    );

    document.querySelectorAll("[data-lang-choice]").forEach((link) => {
      link.addEventListener("click", () => {
        const chosen = link.getAttribute("data-lang-choice");
        if (chosen) {
          try { localStorage.setItem(STORAGE_KEY, chosen); } catch (_) {}
        }
      });
    });

    if (pageId === "index" && currentLang === "pt") {
      try {
        const saved = localStorage.getItem(STORAGE_KEY);
        if ((saved === "en" || saved === "es") && langUrls[saved]) {
          window.location.replace(langUrls[saved]);
        }
      } catch (_) {}
    }
  })();
