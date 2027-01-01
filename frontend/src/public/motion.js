/* Health Hub — Client Motion & UI Helpers (no build step required) */

(function () {
  window.abrirModalCarregando = function () {
    const box = document.getElementById("modal-box");
    const dlg = document.getElementById("modal-root");
    if (box) {
      box.innerHTML =
        '<div class="py-8 text-center text-sm text-slate-600">Carregando...</div>';
    }
    if (dlg && !dlg.open) {
      dlg.showModal();
    }
  };

  window.toggleSettingsDrawer = function (open) {
    const drawer = document.getElementById("settings-drawer");
    const backdrop = document.getElementById("settings-backdrop");
    if (!drawer || !backdrop) return;
    if (open) {
      drawer.classList.add("open");
      backdrop.classList.add("open");
      drawer.setAttribute("aria-hidden", "false");
    } else {
      drawer.classList.remove("open");
      backdrop.classList.remove("open");
      drawer.setAttribute("aria-hidden", "true");
    }
  };

  window.mostrarPreviewMensagem = function (el) {
    const tip = document.getElementById("hh-floating-tooltip");
    if (!tip || !el) return;
    const msg = el.getAttribute("data-preview-msg");
    if (!msg) return;
    tip.textContent = "Mensagem padrão que será enviada:\n\n" + msg;
    tip.style.display = "block";
    const rect = el.getBoundingClientRect();
    const tipW = Math.min(340, tip.offsetWidth || 300);
    let left = rect.left + rect.width / 2 - tipW / 2;
    if (left < 12) left = 12;
    if (left + tipW > window.innerWidth - 12) left = window.innerWidth - tipW - 12;
    let top = rect.top - (tip.offsetHeight || 100) - 10;
    if (top < 12) top = rect.bottom + 10;
    tip.style.left = left + "px";
    tip.style.top = top + "px";
  };

  window.ocultarPreviewMensagem = function () {
    const tip = document.getElementById("hh-floating-tooltip");
    if (tip) tip.style.display = "none";
  };

  document.addEventListener("keydown", function (evt) {
    if (evt.key === "Escape") {
      window.toggleSettingsDrawer(false);
      window.ocultarPreviewMensagem();
    }
  });

  document.addEventListener("click", function (evt) {
    const trigger =
      evt.target && evt.target.closest
        ? evt.target.closest('[hx-target="#modal-box"]')
        : null;
    if (trigger) {
      window.abrirModalCarregando();
    }
  });

  document.addEventListener("DOMContentLoaded", function () {
    document.body.addEventListener("htmx:after:request", function (evt) {
      const target = evt.detail && evt.detail.target;
      if (target && target.id === "modal-box") {
        const dlg = document.getElementById("modal-root");
        if (dlg && !dlg.open) dlg.showModal();
      }
    });
  });

  /* Luz especular reativa ao cursor (.hh-specular) */
  const prefersReduced =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer =
    window.matchMedia && window.matchMedia("(pointer: fine)").matches;

  if (!prefersReduced && finePointer) {
    let rafId = null;
    let lastEvent = null;

    document.addEventListener(
      "pointermove",
      function (evt) {
        lastEvent = evt;
        if (rafId !== null) return;
        rafId = window.requestAnimationFrame(function () {
          rafId = null;
          if (!lastEvent || !lastEvent.target || !lastEvent.target.closest) return;
          const card = lastEvent.target.closest(".hh-specular");
          if (!card) return;
          const rect = card.getBoundingClientRect();
          const x = ((lastEvent.clientX - rect.left) / Math.max(1, rect.width)) * 100;
          const y = ((lastEvent.clientY - rect.top) / Math.max(1, rect.height)) * 100;
          card.style.setProperty("--mx", x.toFixed(1) + "%");
          card.style.setProperty("--my", y.toFixed(1) + "%");
        });
      },
      { passive: true }
    );
  }
})();
