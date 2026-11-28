/* DEVANG Cloud — login page interactions */

(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ------------------------------------------------------------
     Night sky stars
  ------------------------------------------------------------ */
  const starsLayer = $("#stars");

  if (starsLayer) {
    const count = window.innerWidth < 700 ? 38 : 92;
    const fragment = document.createDocumentFragment();

    for (let i = 0; i < count; i += 1) {
      const star = document.createElement("span");
      const size = (0.8 + Math.random() * 1.6).toFixed(2);
      star.className = "star";
      star.style.width = `${size}px`;
      star.style.height = `${size}px`;
      star.style.left = `${(Math.random() * 100).toFixed(2)}%`;
      star.style.top = `${(Math.random() * 38).toFixed(2)}%`;
      star.style.opacity = (0.25 + Math.random() * 0.55).toFixed(2);
      star.style.setProperty("--tw", `${(2.6 + Math.random() * 4.5).toFixed(2)}s`);
      star.style.setProperty("--td", `${(-Math.random() * 6).toFixed(2)}s`);
      fragment.appendChild(star);
    }

    starsLayer.appendChild(fragment);
  }

  /* ------------------------------------------------------------
     Loader + entrance + automatic lights
  ------------------------------------------------------------ */
  const loader = $("#loader");
  const lightsLayer = $("#lightsLayer");

  function switchLightsOn() {
    if (lightsLayer) lightsLayer.classList.add("is-on");
  }

  function cycleLights() {
    if (!lightsLayer) return;
    // On for 15s, then off, and back on just 2s later.
    setTimeout(() => {
      lightsLayer.classList.remove("is-on");
      setTimeout(() => {
        switchLightsOn();
        cycleLights();
      }, 2000);
    }, 15000);
  }

  function reveal() {
    document.body.classList.add("is-ready");
    if (loader) {
      loader.classList.add("is-done");
      setTimeout(() => loader.remove(), 1200);
    }
    // Let the dark night settle for a moment, then the lamps flicker on.
    setTimeout(() => {
      switchLightsOn();
      cycleLights();
    }, reducedMotion ? 300 : 3600);
  }

  if (document.readyState === "complete") {
    setTimeout(reveal, 550);
  } else {
    window.addEventListener("load", () => setTimeout(reveal, 550), { once: true });
  }

  /* ------------------------------------------------------------
     Toast
  ------------------------------------------------------------ */
  const toastEl = $("#toast");
  let toastTimer = null;

  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add("is-show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("is-show"), 3200);
  }

  /* ------------------------------------------------------------
     Tabs
  ------------------------------------------------------------ */
  const form = $("#loginForm");
  const tabInk = $("#tabInk");
  const tabs = $$(".tab");
  const panels = $$(".panel");

  function selectTab(name, index) {
    tabs.forEach((tab, i) => {
      const active = i === index;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    panels.forEach((panel) => {
      panel.classList.toggle("is-active", panel.dataset.panel === name);
    });
    form.dataset.tab = name;
    tabInk.style.transform = `translateX(${index * 100}%)`;
    clearErrors();
  }

  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => selectTab(tab.dataset.tab, index));
  });

  /* ------------------------------------------------------------
     Password visibility
  ------------------------------------------------------------ */
  const eyeBtn = $("#eyeBtn");
  const passwordInput = $("#password");

  eyeBtn.addEventListener("click", () => {
    const show = passwordInput.type === "password";
    passwordInput.type = show ? "text" : "password";
    eyeBtn.classList.toggle("is-on", show);
    eyeBtn.setAttribute("aria-label", show ? "Hide password" : "Show password");
    passwordInput.focus({ preventScroll: true });
  });

  /* ------------------------------------------------------------
     Verification code countdown
  ------------------------------------------------------------ */
  const getCodeBtn = $("#getCode");
  const username2 = $("#username2");
  const codeInput = $("#code");

  getCodeBtn.addEventListener("click", () => {
    const value = username2.value.trim();
    if (!value) {
      markError(username2);
      toast("Enter your username or email first.");
      username2.focus();
      return;
    }

    toast(`Verification code sent to ${value}. (Demo only)`);

    let left = 30;
    getCodeBtn.disabled = true;
    getCodeBtn.textContent = `Resend ${left}s`;

    const timer = setInterval(() => {
      left -= 1;
      if (left <= 0) {
        clearInterval(timer);
        getCodeBtn.disabled = false;
        getCodeBtn.textContent = "Get code";
      } else {
        getCodeBtn.textContent = `Resend ${left}s`;
      }
    }, 1000);
  });

  /* ------------------------------------------------------------
     Validation helpers
  ------------------------------------------------------------ */
  const username = $("#username");
  const agree = $("#agree");
  const card = $("#loginCard");
  const loginBtn = $("#loginBtn");

  function clearErrors() {
    $$(".field").forEach((field) => field.classList.remove("is-error"));
  }

  function markError(input) {
    const field = input.closest(".field");
    if (!field) return;
    field.classList.remove("is-error");
    void field.offsetWidth;
    field.classList.add("is-error");
    setTimeout(() => field.classList.remove("is-error"), 2600);
  }

  function shakeCard() {
    card.classList.remove("is-shake");
    void card.offsetWidth;
    card.classList.add("is-shake");
    setTimeout(() => card.classList.remove("is-shake"), 500);
  }

  $$(".field input").forEach((input) => {
    input.addEventListener("input", () => {
      input.closest(".field")?.classList.remove("is-error");
    });
  });

  /* ------------------------------------------------------------
     Submit
  ------------------------------------------------------------ */
  form.addEventListener("submit", (event) => {
    event.preventDefault();

    const isAccount = form.dataset.tab === "account";
    const userInput = isAccount ? username : username2;
    const secretInput = isAccount ? passwordInput : codeInput;

    let firstInvalid = null;

    if (!userInput.value.trim()) {
      markError(userInput);
      firstInvalid = userInput;
    }

    if (!secretInput.value.trim()) {
      markError(secretInput);
      firstInvalid = firstInvalid || secretInput;
    }

    if (!agree.checked) {
      shakeCard();
      toast("Please tick the agreement box, then press Login.");
      return;
    }

    if (firstInvalid) {
      firstInvalid.focus();
      toast(
        isAccount
          ? "Please enter your username/email and password."
          : "Please enter your username/email and verification code."
      );
      return;
    }

    if (loginBtn.classList.contains("is-loading")) return;

    if (!isAccount) {
      toast("Verification code sign-in is not available yet. Use the Account tab.");
      return;
    }

    loginBtn.classList.add("is-loading");

    fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        userId: username.value.trim().toLowerCase(),
        password: passwordInput.value
      })
    })
      .then((res) =>
        res
          .json()
          .catch(() => ({}))
          .then((data) => ({ ok: res.ok, status: res.status, data }))
      )
      .then(({ ok, status, data }) => {
        if (ok && data.token && data.user) {
          // Same session key the dashboard reads on boot.
          try {
            localStorage.setItem(
              "shivamSolar.auth.v1",
              JSON.stringify({ token: data.token, user: data.user })
            );
          } catch (e) {}
          toast(`Welcome, ${data.user.name}. Opening dashboard...`);
          setTimeout(() => {
            window.location.href = "/";
          }, 500);
          return;
        }

        loginBtn.classList.remove("is-loading");
        shakeCard();
        if (status === 401) {
          markError(username);
          markError(passwordInput);
          toast("Wrong username or password.");
        } else if (status === 403) {
          toast(data.error || "This account is disabled.");
        } else {
          toast(data.error || "Could not sign in. Please try again.");
        }
      })
      .catch(() => {
        loginBtn.classList.remove("is-loading");
        toast("Can't reach the dashboard server. Start START-DASHBOARD.bat and try again.");
      });
  });

  /* ------------------------------------------------------------
     Placeholder links
  ------------------------------------------------------------ */
  $$('a[href="#"]').forEach((link) => {
    if (link.classList.contains("brand")) return;
    link.addEventListener("click", (event) => {
      event.preventDefault();
      toast("This page will be added in the next step.");
    });
  });

  /* ------------------------------------------------------------
     Language selector
  ------------------------------------------------------------ */
  const langSelect = $("#langSelect");
  langSelect.addEventListener("change", () => {
    toast(`Selected ${langSelect.value}. Full translation comes later.`);
  });

  /* ------------------------------------------------------------
     Background parallax
  ------------------------------------------------------------ */
  const parallax = $("#parallax");
  const pointer = { x: 0, y: 0 };
  const smooth = { x: 0, y: 0 };

  window.addEventListener("pointermove", (event) => {
    pointer.x = event.clientX / window.innerWidth - 0.5;
    pointer.y = event.clientY / window.innerHeight - 0.5;
  }, { passive: true });

  function parallaxLoop() {
    smooth.x += (pointer.x - smooth.x) * 0.055;
    smooth.y += (pointer.y - smooth.y) * 0.055;
    if (parallax) {
      parallax.style.transform =
        `translate3d(${(-smooth.x * 16).toFixed(2)}px, ${(-smooth.y * 11).toFixed(2)}px, 0)`;
    }
    requestAnimationFrame(parallaxLoop);
  }

  if (!reducedMotion) requestAnimationFrame(parallaxLoop);

  /* ------------------------------------------------------------
     Floating light motes (canvas)
  ------------------------------------------------------------ */
  const canvas = $("#motes");
  const ctx = canvas ? canvas.getContext("2d") : null;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  let motes = [];
  let viewWidth = 0;
  let viewHeight = 0;

  function seedMotes() {
    const count = window.innerWidth < 700 ? 26 : 54;
    motes = Array.from({ length: count }, () => ({
      x: Math.random() * viewWidth,
      y: Math.random() * viewHeight,
      radius: (0.6 + Math.random() * 1.7) * dpr,
      driftX: (Math.random() - 0.5) * 0.16 * dpr,
      rise: (0.12 + Math.random() * 0.32) * dpr,
      alpha: 0.14 + Math.random() * 0.5,
      sway: 0.25 + Math.random() * 0.9,
      phase: Math.random() * Math.PI * 2,
      warm: Math.random() < 0.72
    }));
  }

  function resizeCanvas() {
    if (!canvas) return;
    viewWidth = window.innerWidth;
    viewHeight = window.innerHeight;
    canvas.width = Math.round(viewWidth * dpr);
    canvas.height = Math.round(viewHeight * dpr);
    seedMotes();
  }

  let time = 0;

  function drawMotes() {
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.globalCompositeOperation = "lighter";

    for (const mote of motes) {
      mote.y -= mote.rise;
      mote.x += mote.driftX + Math.sin(time * 0.001 + mote.phase) * mote.sway * 0.05;

      if (mote.y < -12) {
        mote.y = viewHeight * dpr + 12;
        mote.x = Math.random() * viewWidth * dpr;
      }
      if (mote.x < -12) mote.x = viewWidth * dpr + 12;
      if (mote.x > viewWidth * dpr + 12) mote.x = -12;

      const glow = ctx.createRadialGradient(mote.x, mote.y, 0, mote.x, mote.y, mote.radius * 5);
      const color = mote.warm ? "255, 198, 120" : "210, 235, 255";
      glow.addColorStop(0, `rgba(${color}, ${mote.alpha})`);
      glow.addColorStop(0.4, `rgba(${color}, ${mote.alpha * 0.35})`);
      glow.addColorStop(1, `rgba(${color}, 0)`);

      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(mote.x, mote.y, mote.radius * 5, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.globalCompositeOperation = "source-over";
    time += 16;
    if (!reducedMotion) requestAnimationFrame(drawMotes);
  }

  if (canvas && ctx && !reducedMotion) {
    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);
    drawMotes();
  }
})();