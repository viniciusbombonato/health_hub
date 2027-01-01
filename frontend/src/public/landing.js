/* Health Hub — Landing Page Scrollytelling, Sticky Mockups & Parallax */

(function () {
  function initLanding() {
    const steps = Array.from(document.querySelectorAll(".hh-sticky-step"));
    const screens = Array.from(document.querySelectorAll(".hh-mockup-screen"));
    const tabs = Array.from(document.querySelectorAll(".hh-mockup-tab"));

    function setActiveStep(idx) {
      steps.forEach(function (el, i) {
        el.classList.toggle("active", i === idx);
      });
      screens.forEach(function (el, i) {
        el.classList.toggle("active", i === idx);
      });
      tabs.forEach(function (el, i) {
        el.classList.toggle("active", i === idx);
      });
    }

    steps.forEach(function (step, idx) {
      step.addEventListener("click", function () {
        setActiveStep(idx);
      });
    });

    tabs.forEach(function (tab, idx) {
      tab.addEventListener("click", function () {
        setActiveStep(idx);
      });
    });

    const prefersReduced =
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) return;

    const hasGsap = typeof window.gsap !== "undefined";
    const hasScrollTrigger = typeof window.ScrollTrigger !== "undefined";
    const hasLenis = typeof window.Lenis !== "undefined";

    if (hasGsap && hasScrollTrigger) {
      window.gsap.registerPlugin(window.ScrollTrigger);
    }

    /* Smooth scroll (Lenis) integrado ao GSAP */
    if (hasLenis) {
      try {
        const lenis = new window.Lenis({
          duration: 1.05,
          easing: function (t) {
            return Math.min(1, 1.001 - Math.pow(2, -10 * t));
          },
          smoothWheel: true,
        });
        if (hasGsap && hasScrollTrigger) {
          lenis.on("scroll", window.ScrollTrigger.update);
          window.gsap.ticker.add(function (time) {
            lenis.raf(time * 1000);
          });
          window.gsap.ticker.lagSmoothing(0);
        } else {
          function raf(time) {
            lenis.raf(time);
            window.requestAnimationFrame(raf);
          }
          window.requestAnimationFrame(raf);
        }
      } catch (_err) {
        // Fallback para scroll nativo
      }
    }

    if (!hasGsap || !hasScrollTrigger) return;

    const gsap = window.gsap;
    const ScrollTrigger = window.ScrollTrigger;

    /* Hero Parallax */
    const heroMain = document.querySelector(".hh-parallax-main");
    if (heroMain) {
      gsap.to(heroMain, {
        y: -36,
        ease: "none",
        scrollTrigger: {
          trigger: ".hh-landing-hero",
          start: "top top",
          end: "bottom top",
          scrub: 0.6,
        },
      });
    }

    document.querySelectorAll(".hh-parallax-float").forEach(function (el, i) {
      gsap.to(el, {
        y: i % 2 === 0 ? -54 : -26,
        ease: "none",
        scrollTrigger: {
          trigger: ".hh-landing-hero",
          start: "top top",
          end: "bottom top",
          scrub: 0.6,
        },
      });
    });

    /* Scrollytelling Text Reveal */
    document.querySelectorAll(".hh-reveal-line").forEach(function (line) {
      gsap.fromTo(
        line,
        { opacity: 0.22, y: 18 },
        {
          opacity: 1,
          y: 0,
          ease: "none",
          scrollTrigger: {
            trigger: line,
            start: "top 88%",
            end: "top 52%",
            scrub: 0.5,
          },
        }
      );
    });

    /* Sticky Showcase sync em desktop */
    if (window.matchMedia("(min-width: 960px)").matches) {
      steps.forEach(function (step, idx) {
        ScrollTrigger.create({
          trigger: step,
          start: "top 55%",
          end: "bottom 45%",
          onEnter: function () {
            setActiveStep(idx);
          },
          onEnterBack: function () {
            setActiveStep(idx);
          },
        });
      });
    }

    /* Bento Grid entrance */
    const bentoCards = document.querySelectorAll(".hh-bento-card");
    if (bentoCards.length) {
      gsap.fromTo(
        bentoCards,
        { opacity: 0.15, y: 24 },
        {
          opacity: 1,
          y: 0,
          duration: 0.6,
          stagger: 0.08,
          ease: "power3.out",
          scrollTrigger: {
            trigger: ".hh-bento-grid",
            start: "top 84%",
            once: true,
          },
        }
      );
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initLanding);
  } else {
    initLanding();
  }
})();
