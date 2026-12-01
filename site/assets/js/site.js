(function () {
  const lightboxDialog = document.getElementById("lightbox-dialog");
  const lightboxImg = document.getElementById("lightbox-img");
  const lightboxCaption = document.getElementById("lightbox-caption");
  const lightboxClose = document.getElementById("lightbox-close");

  if (lightboxDialog && lightboxImg && lightboxCaption && lightboxClose) {
    document.querySelectorAll("[data-open-lightbox]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const src = btn.getAttribute("data-img-src") || "";
        const caption = btn.getAttribute("data-img-caption") || "";
        lightboxImg.src = src;
        lightboxImg.alt = caption;
        lightboxCaption.textContent = caption;
        if (typeof lightboxDialog.showModal === "function") {
          lightboxDialog.showModal();
        }
      });
    });

    lightboxClose.addEventListener("click", () => lightboxDialog.close());
    lightboxDialog.addEventListener("click", (event) => {
      if (event.target === lightboxDialog) lightboxDialog.close();
    });
  }

  const contactDialog = document.getElementById("contact-dialog");
  const contactClose = document.getElementById("contact-close");
  const mobilePopover = document.getElementById("mobile-nav-popover");

  document.querySelectorAll("[data-open-contact]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (mobilePopover && typeof mobilePopover.hidePopover === "function") {
        try {
          mobilePopover.hidePopover();
        } catch (_) {}
      }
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