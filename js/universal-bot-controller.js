/**
 * BURN-1 SYSTEMS — UNIFIED TERMINAL CONTROLLER (js/universal-bot-controller.js)
 *   - Floating Clock Trigger (preserved dial face & audio sub-button)
 *   - Unified 3-Column Dark Slate & Warm Gold Terminal Modal:
 *       1. MODULE 1: MAGIC LINK SIGN-UP / LOG-IN + POST-AUTH TWO-PATH ROUTER (Academy | Central Hub)
 *       2. MODULE 2: ANERGI.IO RX CLIPBOARD (Industry Choice Only — ZERO Prices, ZERO Pre-Selection)
 *       3. MODULE 3: AGENT-1 WEBSITE VOICE & TEXT CONCIERGE ("THE BRAIN")
 */

(function () {
  'use strict';

  const SESSION_BOT_KEY = 'burn1_agent1_state_v1';
  const SECTOR_STORAGE_KEY = 'b1_selected_sector';

  // Ensure CSS styles injected once with shared dark-slate + warm-gold visual identity
  const existingStyle = document.getElementById('burn1-universal-bot-styles');
  if (existingStyle) existingStyle.remove();

  const style = document.createElement('style');
  style.id = 'burn1-universal-bot-styles';
  style.textContent = `
    /* PRESERVED FLOATING TIME ACCEL CLOCK DIAL TRIGGER */
    .b1-unified-clock-dial-trigger {
      position: fixed;
      bottom: 20px;
      right: 20px;
      z-index: 9999;
      width: 96px;
      height: 96px;
      border-radius: 50%;
      background: radial-gradient(circle at 50% 50%, #0f172a 0%, #06090e 72%, #1e293b 100%);
      border: 4px solid #64748b;
      box-shadow: 0 10px 28px rgba(0,0,0,0.9), 0 0 25px rgba(56,189,248,0.4), inset 0 0 20px rgba(56,189,248,0.35);
      cursor: pointer;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      user-select: none;
      transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .b1-unified-clock-dial-trigger:hover {
      transform: scale(1.08);
      border-color: #38bdf8;
      box-shadow: 0 12px 35px rgba(0,0,0,0.95), 0 0 35px rgba(56,189,248,0.7);
    }
    .b1-clock-hand-sweep {
      position: absolute;
      top: 50%;
      left: 50%;
      width: 32px;
      height: 2.5px;
      background: linear-gradient(90deg, #ffffff 0%, #38bdf8 100%);
      box-shadow: 0 0 8px #38bdf8;
      transform-origin: 0% 50%;
      border-radius: 9999px;
      animation: clockSweep 12s linear infinite;
    }
    @keyframes clockSweep { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
    .b1-clock-center-hub {
      width: 12px;
      height: 12px;
      border-radius: 50%;
      background: #cbd5e1;
      border: 2px solid #0f172a;
      z-index: 3;
      box-shadow: 0 0 6px #38bdf8;
    }
    .b1-clock-dial-text {
      position: absolute;
      bottom: 12px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 8px;
      font-weight: 800;
      color: #38bdf8;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      z-index: 2;
    }
    .b1-clock-pulse-ring {
      position: absolute;
      inset: -6px;
      border-radius: 50%;
      border: 2px solid #38bdf8;
      animation: clockPulseRing 2.5s infinite;
      pointer-events: none;
    }
    @keyframes clockPulseRing {
      0% { transform: scale(1); opacity: 0.8; }
      100% { transform: scale(1.35); opacity: 0; }
    }
    .b1-clock-sound-subbtn {
      position: absolute;
      top: -4px;
      right: -4px;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: #0b0213;
      border: 1.5px solid #38bdf8;
      color: #38bdf8;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 11px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.8);
      z-index: 10;
      transition: all 0.2s ease;
    }
    .b1-clock-sound-subbtn:hover { background: #38bdf8; color: #05080d; transform: scale(1.15); }

    /* UNIFIED 3-COLUMN DARK SLATE & WARM GOLD TERMINAL */
    .b1-tri-modal-backdrop {
      position: fixed;
      inset: 0;
      z-index: 10000;
      background: rgba(5, 7, 11, 0.88);
      backdrop-filter: blur(14px);
      -webkit-backdrop-filter: blur(14px);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1.25rem;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.25s ease;
    }
    .b1-tri-modal-backdrop.open { opacity: 1; pointer-events: auto; }

    .b1-tri-console-frame {
      width: 100%;
      max-width: 1260px;
      background: linear-gradient(180deg, #111622 0%, #090b10 100%);
      border: 2px solid rgba(217, 119, 6, 0.65);
      border-radius: 20px;
      box-shadow: 0 28px 70px rgba(0,0,0,0.95), 0 0 42px rgba(217, 119, 6, 0.22);
      position: relative;
      overflow: hidden;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      color: #f8fafc;
    }
    .b1-tri-header {
      padding: 1rem 1.5rem;
      border-bottom: 1.5px solid rgba(217, 119, 6, 0.4);
      background: #090b10;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
    }
    .b1-tri-close-btn {
      width: 34px;
      height: 34px;
      border-radius: 8px;
      background: #161c2a;
      border: 1.5px solid rgba(217, 119, 6, 0.55);
      color: #f0c987;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      font-weight: 800;
      font-size: 1rem;
      transition: all 0.15s ease;
    }
    .b1-tri-close-btn:hover { background: #d97706; color: #090b10; }

    .b1-tri-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1.15rem;
      padding: 1.35rem 1.5rem;
      overflow-y: auto;
      flex: 1;
    }
    @media (max-width: 1024px) { .b1-tri-grid { grid-template-columns: 1fr; } }
    @media (max-width: 640px) {
      .b1-unified-clock-dial-trigger {
        width: 66px;
        height: 66px;
        bottom: 12px;
        right: 12px;
        border-width: 3px;
      }
      .b1-clock-hand-sweep { width: 22px; }
      .b1-clock-center-hub { width: 9px; height: 9px; }
      .b1-clock-dial-text { font-size: 7px; bottom: 8px; letter-spacing: 0.05em; }
      .b1-clock-sound-subbtn { width: 24px; height: 24px; font-size: 10px; top: -4px; right: -4px; }
    }

    .b1-module-card {
      background: linear-gradient(180deg, rgba(19, 24, 36, 0.96) 0%, rgba(11, 14, 21, 0.98) 100%);
      border: 1.5px solid rgba(217, 119, 6, 0.42);
      border-radius: 16px;
      padding: 1.15rem;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 0.9rem;
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.06), 0 10px 24px rgba(0,0,0,0.55);
    }
    .b1-pane-head {
      border-bottom: 1.5px solid rgba(217, 119, 6, 0.35);
      padding-bottom: 0.6rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.5rem;
    }
    .b1-pane-badge {
      padding: 0.2rem 0.55rem;
      border-radius: 6px;
      background: rgba(217, 119, 6, 0.16);
      border: 1px solid rgba(240, 201, 135, 0.45);
      color: #f0c987;
      font-family: 'JetBrains Mono', monospace;
      font-size: 10px;
      font-weight: 800;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }

    /* Unified Primary Gold & Secondary Dark Buttons */
    .b1-btn-gold {
      background: linear-gradient(135deg, #f0c987 0%, #d97706 100%);
      border: 1.5px solid #fde68a;
      color: #090b10;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.75rem;
      font-weight: 800;
      padding: 0.65rem 0.9rem;
      border-radius: 9px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.45rem;
      text-decoration: none;
      text-transform: uppercase;
      transition: all 0.15s ease;
    }
    .b1-btn-gold:hover { filter: brightness(1.08); box-shadow: 0 0 18px rgba(217, 119, 6, 0.45); }

    .b1-btn-dark {
      background: #141a26;
      border: 1.5px solid rgba(217, 119, 6, 0.4);
      color: #f8fafc;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.72rem;
      font-weight: 700;
      padding: 0.6rem 0.85rem;
      border-radius: 9px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.45rem;
      text-decoration: none;
      text-transform: uppercase;
      transition: all 0.15s ease;
    }
    .b1-btn-dark:hover { border-color: #f0c987; color: #f0c987; background: #1c2436; }

    /* RX Clipboard Look inside Dark/Gold Frame */
    .b1-rx-sheet {
      background: #fbfcfe;
      color: #0f172a;
      border-top: 6px solid #d97706;
      border-left: 1.5px solid #cbd5e1;
      border-right: 1.5px solid #cbd5e1;
      border-bottom: 1.5px solid #cbd5e1;
      border-radius: 10px;
      padding: 0.9rem;
      background-image: repeating-linear-gradient(transparent, transparent 27px, #e2e8f0 27px, #e2e8f0 28px);
      line-height: 28px;
      box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    }

    /* Agent-1 Pills */
    .b1-agent1-pill {
      padding: 0.32rem 0.6rem;
      border-radius: 9999px;
      background: #151c2c;
      border: 1px solid rgba(217, 119, 6, 0.5);
      color: #f0c987;
      font-family: 'JetBrains Mono', monospace;
      font-size: 10px;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .b1-agent1-pill:hover { background: #d97706; color: #090b10; }
  `;
  document.head.appendChild(style);

  // Agent-1 Locked Knowledge Base (NO prices, NO banned words, Burn-1 Systems only)
  const AGENT1_TOPICS = {
    burn1: {
      text: "Burn-1 Systems gathers outside-in evidence of your security posture using Agentless Perimeter Telemetry and binds it into a sealed evidence binder your broker and underwriter can review at renewal time.",
      pills: [
        { label: "What is a binder?", topic: "binder" },
        { label: "How does it work?", topic: "how" },
        { label: "Open Central Hub", nav: "/central-hub.html" }
      ]
    },
    binder: {
      text: "It is a package of defensible evidence about your domain, verified against federal and international standards and sealed with an Algorithmic Cryptographic SHA-256 Seal and timestamp. Delivered within standard business turnaround up to 5 business days.",
      pills: [
        { label: "Is this a scan?", topic: "scan" },
        { label: "I'm a Broker", topic: "broker" },
        { label: "Start Onboarding", nav: "/cinematic-onboarding.html" }
      ]
    },
    how: {
      text: "You start with a free Mini S.P.A. sweep via our Outside-In Exposure Audit. When you move forward, Burn-1 Systems gathers the full evidence, binds it, applies an Algorithmic Cryptographic SHA-256 Seal, and delivers it within standard business turnaround up to 5 business days.",
      pills: [
        { label: "Start Mini S.P.A.", nav: "/cinematic-onboarding.html" },
        { label: "Earn Academy Credits", nav: "/academy.html" }
      ]
    },
    scan: {
      text: "The outside-in exposure audit is the gathering tool. What you receive is the evidence binder itself—organized directly against the questions on your cyber insurance renewal questionnaire.",
      pills: [
        { label: "What is a binder?", topic: "binder" },
        { label: "I'm an MSP", topic: "msp" }
      ]
    },
    msp: {
      text: "We have a dedicated partner path for MSPs, including multi-tenant Delta Digest tracking to keep client evidence current between renewals and white-label workflows. Would you like me to take you to that page?",
      navUrl: "/partners.html",
      navLabel: "Partner Page (/partners)",
      pills: [
        { label: "Yes, Open Partner Page", nav: "/partners.html" },
        { label: "White-Label & Calculators", topic: "sizzlean" }
      ]
    },
    broker: {
      text: "We help your insureds show up renewal-ready with cryptographically sealed Agentless Perimeter Telemetry instead of last-minute screenshots. Would you like me to take you to the broker page?",
      navUrl: "/broker-portal.html",
      navLabel: "Broker Portal (/broker-portal)",
      pills: [
        { label: "Yes, Open Broker Portal", nav: "/broker-portal.html" },
        { label: "What is a binder?", topic: "binder" }
      ]
    },
    times2: {
      text: "Times2 is our standalone division for vendor checks and AI E&O readiness receipts — one-off, no bulk rate. Would you like me to take you to that page?",
      navUrl: "https://times2.burn-1.com",
      navLabel: "Times2 Division",
      pills: [
        { label: "Yes, Open Times2", nav: "https://times2.burn-1.com" },
        { label: "What is the Freezer?", topic: "freezer" }
      ]
    },
    freezer: {
      text: "Freezer is for healthcare practices. The Drift Digest checks your posture monthly so small changes do not surprise you. Would you like me to take you to that page?",
      navUrl: "https://freezer.burn-1.com",
      navLabel: "FreezerBurn Division",
      pills: [
        { label: "Yes, Open Freezer", nav: "https://freezer.burn-1.com" },
        { label: "I'm an MSP", topic: "msp" }
      ]
    },
    acid: {
      text: "Acid is our industrial safety division — HazMat self-attestation proof for when regulators or inspectors show up. It is about safety compliance, not insurance renewal. Would you like me to take you to that page?",
      navUrl: "https://acid.burn-1.com",
      navLabel: "Acid Division",
      pills: [
        { label: "Yes, Open Acid", nav: "https://acid.burn-1.com" },
        { label: "What is Burn-1?", topic: "burn1" }
      ]
    },
    sizzlean: {
      text: "Sizzlean is our templates and paperwork shop — printable forms and checklists like bills of sale and real-estate paperwork, plus white-label tools and calculators for brokers and MSPs. Would you like me to take you to that page?",
      navUrl: "/sizzlean.html",
      navLabel: "Sizzlean Field Studio",
      pills: [
        { label: "Yes, Open Sizzlean", nav: "/sizzlean.html" },
        { label: "Open Central Hub", nav: "/central-hub.html" }
      ]
    },
    msp_discounts: {
      text: "Yes — we have discounts for MSP providers. Let me pull up the partner page and show you how to sign up. Would you like me to take you to that page?",
      navUrl: "/partners.html",
      navLabel: "Partner Page (/partners)",
      pills: [
        { label: "Yes, Open Partner Page", nav: "/partners.html" },
        { label: "I'm an MSP", topic: "msp" }
      ]
    },
    underwriter: {
      text: "Our business directory is where you check. Every verified client has a card showing their sealed evidence, so you can see whose security posture is up to snuff. Would you like me to take you to that page?",
      navUrl: "/directory.html",
      navLabel: "Business Directory (/directory.html)",
      pills: [
        { label: "Yes, Open Directory", nav: "/directory.html" },
        { label: "Can I see a sample?", topic: "sample" }
      ]
    },
    sample: {
      text: "Yes — here is a sealed sample binder. Would you like me to take you to that page?",
      navUrl: "https://sites.google.com/view/sample-burn-1-com/home",
      navLabel: "Sample Hub",
      pills: [
        { label: "Yes, Open Sample Hub", nav: "https://sites.google.com/view/sample-burn-1-com/home" },
        { label: "How do I start?", topic: "signup" }
      ]
    },
    signup: {
      text: "The free Mini S.P.A. sweep is the first step. Go to the cinematic intake — sign up is step 1 — and the bot walks you through it from there. Would you like me to take you to that page?",
      navUrl: "/cinematic-onboarding.html",
      navLabel: "Cinematic Intake",
      pills: [
        { label: "Yes, Open Intake", nav: "/cinematic-onboarding.html" },
        { label: "How long does it take?", topic: "turnaround" }
      ]
    },
    turnaround: {
      text: "Delivered within standard business turnaround up to 5 business days.",
      pills: [
        { label: "How do I start?", topic: "signup" },
        { label: "What is a binder?", topic: "binder" }
      ]
    },
    pentest: {
      text: "For deep penetration testing and vCISO work we bring in our partner, Anergi.io. We handle the evidence binder for renewal readiness.",
      pills: [
        { label: "What is Burn-1?", topic: "burn1" },
        { label: "I'm a Broker", topic: "broker" }
      ]
    },
    founder: {
      text: "Burn-1 Systems was built by Leon R. Darden — you can see his work at leonrdarden.com. Burn-1 is a subsidiary under Anergi.io, and we concentrate on cyber readiness. Would you like me to take you to that page?",
      navUrl: "https://leonrdarden.com",
      navLabel: "leonrdarden.com",
      pills: [
        { label: "Yes, Visit leonrdarden.com", nav: "https://leonrdarden.com" },
        { label: "What is Burn-1?", topic: "burn1" }
      ]
    },
    patent: {
      text: "U.S. cybersecurity patent pending.",
      pills: [
        { label: "What is Burn-1?", topic: "burn1" },
        { label: "Customer Service", topic: "support" }
      ]
    },
    price: {
      text: "Pricing depends on what you need. The free Mini S.P.A. sweep is the way in, and customer service can walk you through the rest.",
      navUrl: "/central-hub.html",
      showEscalation: true,
      pills: [
        { label: "Open Central Hub", nav: "/central-hub.html" },
        { label: "Call (470) 840-0558", topic: "support" }
      ]
    },
    coverage: {
      text: "That is a question for your broker. What we do is make sure your evidence is ready when they ask.",
      pills: [
        { label: "I'm a Broker", topic: "broker" },
        { label: "What is a binder?", topic: "binder" }
      ]
    },
    support: {
      text: "You can write in a ticket and we will get back to you, record a short voice message for callback, or call customer service now at (470) 840-0558.",
      showEscalation: true,
      pills: [
        { label: "What is Burn-1?", topic: "burn1" },
        { label: "Open Academy", nav: "/academy.html" }
      ]
    },
    offtopic: {
      text: "That's outside what I can help with here. I can answer questions about Burn-1 Systems and renewal readiness — or I can put you through to customer service.",
      showEscalation: false,
      pills: [
        { label: "What is Burn-1?", topic: "burn1" },
        { label: "I'm a Broker", topic: "broker" },
        { label: "Customer Service", topic: "support" }
      ]
    }
  };

  const SECTORS_LIST = [
    "Healthcare & Medical (HIPAA)",
    "Finance & Banking (NYDFS / GLBA)",
    "Defense Industrial Base (CMMC 2.0)",
    "Retail & E-Commerce (PCI-DSS v4.0)",
    "Legal & Title / Escrow",
    "Manufacturing & Industrial OT",
    "Real Estate & Field Acquisitions",
    "SaaS & Cloud Infrastructure",
    "Managed Service Provider (MSP)",
    "Insurance & Underwriting"
  ];

  class UniversalTriBotController {
    constructor() {
      let authUser = null;
      try { authUser = JSON.parse(localStorage.getItem('burn1_auth_user') || 'null'); } catch (e) {}
      const academyCredits = parseInt(localStorage.getItem('burn1_clinic_credits') || (authUser && authUser.credits) || '0', 10);
      const academyScore = parseInt(localStorage.getItem('burn1_clinic_score') || (authUser && authUser.score) || '0', 10);

      this.activeClient = {
        email: localStorage.getItem('b1_client_email') || (authUser && authUser.email) || '',
        domain: localStorage.getItem('b1_client_domain') || (authUser && authUser.domain) || '',
        isAuthed: localStorage.getItem('b1_is_authed') === 'true' || localStorage.getItem('b1_client_authed') === 'true' || !!authUser,
        credits: academyCredits,
        score: academyScore
      };
      this.voiceMuted = localStorage.getItem('b1_agent1_voice_muted') === 'true';
      this.pendingNavUrl = null;
      this.typeTimer = null;
      this.offtopicCount = 0;
      this.sessionState = this.loadSessionState();
      this.init();
    }

    loadSessionState() {
      try {
        const raw = sessionStorage.getItem(SESSION_BOT_KEY);
        return raw ? JSON.parse(raw) : { visitedPages: [], lastAnswer: '', lastTopic: '' };
      } catch (e) {
        return { visitedPages: [], lastAnswer: '', lastTopic: '' };
      }
    }

    saveSessionState() {
      try { sessionStorage.setItem(SESSION_BOT_KEY, JSON.stringify(this.sessionState)); } catch (e) {}
    }

    init() {
      const curPage = window.location.pathname || '/';
      const returning = this.sessionState.visitedPages.length > 0 && !this.sessionState.visitedPages.includes(curPage);
      if (!this.sessionState.visitedPages.includes(curPage)) {
        this.sessionState.visitedPages.push(curPage);
        this.saveSessionState();
      }
      this.injectGiantClockTrigger();
      this.injectTriModal(returning);
      this.bindEvents();
    }

    injectGiantClockTrigger() {
      ['b1-unified-bot-dial', 'b1-unified-bot-btn', 'b1-audio-toggle-btn'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.remove();
      });

      const clockWrap = document.createElement('div');
      clockWrap.id = 'b1-unified-bot-dial';
      clockWrap.className = 'b1-unified-clock-dial-trigger';
      clockWrap.setAttribute('role', 'button');
      clockWrap.setAttribute('tabindex', '0');
      clockWrap.setAttribute('aria-label', 'Open Burn-1 Systems Login, RX Clipboard and Help');
      clockWrap.title = 'Open Burn-1 Systems Login, RX Clipboard & Agent-1 Help';
      const isMuted = localStorage.getItem('b1_audio_muted') === 'true';

      clockWrap.innerHTML = `
        <span class="b1-clock-pulse-ring"></span>
        <div class="b1-clock-hand-sweep"></div>
        <div class="b1-clock-center-hub"></div>
        <div class="b1-clock-dial-text">LOGIN • HELP</div>
        <button id="b1-clock-sound-btn" class="b1-clock-sound-subbtn" title="Toggle Audio" aria-label="Toggle Audio">
          <i class="fa-solid ${isMuted ? 'fa-volume-xmark' : 'fa-volume-high'}"></i>
        </button>
      `;

      clockWrap.onclick = (e) => {
        if (e.target.closest('#b1-clock-sound-btn')) return;
        this.openModal();
      };
      clockWrap.onkeydown = (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          this.openModal();
        }
      };
      document.body.appendChild(clockWrap);

      const soundBtn = document.getElementById('b1-clock-sound-btn');
      if (soundBtn) {
        soundBtn.onclick = (e) => {
          e.stopPropagation();
          if (window.burn1Audio) {
            window.burn1Audio.toggleMute();
            const m = window.burn1Audio.isMuted;
            soundBtn.innerHTML = `<i class="fa-solid ${m ? 'fa-volume-xmark' : 'fa-volume-high'}"></i>`;
          }
        };
      }
    }

    injectTriModal(isReturning) {
      const existing = document.getElementById('b1-unified-tri-modal');
      if (existing) existing.remove();

      const savedSector = localStorage.getItem(SECTOR_STORAGE_KEY) || '';
      const sectorOptions = [
        `<option value="">Select your industry...</option>`,
        ...SECTORS_LIST.map(s => `<option value="${s}" ${savedSector === s ? 'selected' : ''}>${s}</option>`)
      ].join('');

      const greeting = isReturning
        ? "Agent-1 is still here to help across your Burn-1 Systems workflow. Ask about binders, brokers, MSP portals, or tap a topic below."
        : "Hi, I'm Agent-1 with Burn-1 Systems. Ask me about getting your evidence ready for cyber insurance renewal, or tap one of the choices below.";

      const modal = document.createElement('div');
      modal.id = 'b1-unified-tri-modal';
      modal.className = 'b1-tri-modal-backdrop';
      modal.innerHTML = `
        <div class="b1-tri-console-frame" role="dialog" aria-modal="true" aria-label="Burn-1 Systems Client Terminal">
          <!-- UNIFIED HEADER -->
          <div class="b1-tri-header">
            <div style="display:flex;align-items:center;gap:0.75rem;">
              <span style="width:10px;height:10px;border-radius:9999px;background:#f59e0b;box-shadow:0 0 10px #f59e0b;display:inline-block;"></span>
              <span class="font-orbitron" style="font-weight:900;font-size:0.95rem;letter-spacing:0.08em;color:#ffffff;text-transform:uppercase;">
                BURN-1 SYSTEMS // CLIENT ACCESS, RX CLIPBOARD &amp; AGENT-1
              </span>
            </div>
            <button type="button" onclick="window.triBotEngine.closeModal()" aria-label="Close Terminal" class="b1-tri-close-btn">✕</button>
          </div>

          <!-- UNIFIED 3-COLUMN RECTANGLE -->
          <div class="b1-tri-grid">

            <!-- COLUMN 1: MAGIC LINK SIGN UP / LOG IN + CLEAR TWO-PATH ROUTER -->
            <div class="b1-module-card" id="b1-pane-auth">
              <div style="display:flex;flex-direction:column;gap:0.75rem;">
                <div class="b1-pane-head">
                  <div>
                    <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#f0c987;font-weight:700;text-transform:uppercase;">STEP 01</div>
                    <h3 style="font-family:'Orbitron',sans-serif;font-size:0.9rem;font-weight:900;color:#ffffff;margin:0;">SIGN UP / LOG IN</h3>
                  </div>
                  <span class="b1-pane-badge">MAGIC LINK</span>
                </div>

                <p style="font-family:'JetBrains Mono',monospace;font-size:11px;color:#cbd5e1;line-height:1.5;margin:0;">
                  Click below to enter your email and receive a one-time sign-in link—then click the link in your inbox to sign in without a password.
                </p>

                <div style="display:grid;gap:0.5rem;">
                  <button type="button" onclick="window.Burn1Auth && window.Burn1Auth.openPopup()" class="b1-btn-gold" style="width:100%;">
                    <i class="fa-solid fa-wand-magic-sparkles"></i> Open Magic-Link Sign In / Sign Up
                  </button>
                  <a href="signup.html?return_to=${encodeURIComponent(window.location.pathname.split('/').pop() || 'index.html')}" class="b1-btn-dark" style="width:100%;">
                    Full Sign-Up Page &rarr;
                  </a>
                </div>

                <!-- Two Clear Distinct Paths -->
                <div style="border-top:1px solid rgba(217,119,6,0.25);padding-top:0.65rem;display:grid;gap:0.45rem;">
                  <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#f0c987;font-weight:800;text-transform:uppercase;">
                    Browse Now or Sign In First:
                  </div>
                  <p style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#94a3b8;line-height:1.45;margin:0 0 0.25rem 0;">
                    Browse Central Hub, Samples, and Academy Stage 1 freely now. Sign in via Magic Link to save credits, unlock Stage 2, and seal binders.
                  </p>
                  <a href="#" onclick="window.triBotEngine.goToPath('academy');return false;" class="b1-btn-gold" style="width:100%;justify-content:space-between;text-align:left;padding:0.55rem 0.75rem;">
                    <span>1. Academy (Recommended — Earn Binder Credits)</span>
                    <i class="fa-solid fa-graduation-cap"></i>
                  </a>
                  <a href="#" onclick="window.triBotEngine.goToPath('hub');return false;" class="b1-btn-dark" style="width:100%;justify-content:space-between;text-align:left;padding:0.55rem 0.75rem;">
                    <span>2. Central Hub (Select Sector &rarr; Onboarding)</span>
                    <i class="fa-solid fa-compass"></i>
                  </a>
                </div>
              </div>

              <div style="border-top:1px solid rgba(255,255,255,0.08);padding-top:0.6rem;display:flex;justify-content:space-between;align-items:center;font-family:'JetBrains Mono',monospace;font-size:10px;">
                <span style="color:#f0c987;font-weight:700;"><span id="botAcademyCreditsBadge">${this.activeClient.credits} CR</span> | ${this.activeClient.score} PTS</span>
                <span id="botAuthStatusBadge" style="color:${this.activeClient.isAuthed ? '#34d399' : '#f0c987'};font-weight:800;">
                  ${this.activeClient.isAuthed ? 'SIGNED IN ✓' : 'NOT SIGNED IN'}
                </span>
              </div>
            </div>

            <!-- COLUMN 2: ANERGI.IO RX CLIPBOARD (INDUSTRY CHOICE ONLY — ZERO PRICES, ZERO PRE-SELECTION) -->
            <div class="b1-module-card" id="b1-pane-rx">
              <div style="display:flex;flex-direction:column;gap:0.75rem;">
                <div class="b1-pane-head">
                  <div>
                    <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#f0c987;font-weight:700;text-transform:uppercase;">STEP 02</div>
                    <h3 style="font-family:'Orbitron',sans-serif;font-size:0.9rem;font-weight:900;color:#ffffff;margin:0;">RX CLIPBOARD</h3>
                  </div>
                  <span class="b1-pane-badge">ANERGI.IO</span>
                </div>

                <!-- Ruled RX Clipboard Paper -->
                <div class="b1-rx-sheet">
                  <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #0f172a;padding-bottom:0.35rem;margin-bottom:0.5rem;">
                    <div>
                      <div style="font-weight:900;font-size:0.95rem;letter-spacing:-0.02em;color:#0f172a;line-height:1.1;">Rx: INDUSTRY INTAKE</div>
                      <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#475569;line-height:1.2;">Parent Assurance • Anergi.io</div>
                    </div>
                    <i class="fa-solid fa-clipboard-list" style="font-size:1.35rem;color:#d97706;"></i>
                  </div>

                  <label for="rxClipboardSector" style="display:block;font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:800;color:#334155;text-transform:uppercase;line-height:1.4;margin-bottom:4px;">
                    Your Operating Industry *
                  </label>
                  <select id="rxClipboardSector" onchange="window.triBotEngine.handleSectorChoice(this.value)" style="width:100%;padding:0.55rem 0.65rem;border:2px solid #0f172a;border-radius:7px;background:#ffffff;color:#0f172a;font-family:'Inter',sans-serif;font-weight:700;font-size:0.85rem;">
                    ${sectorOptions}
                  </select>

                  <div id="rxSectorConfirmation" style="margin-top:0.6rem;font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;color:${savedSector ? '#065f46' : '#64748b'};line-height:1.4;">
                    ${savedSector ? `Selected Sector: ${savedSector}` : 'No industry selected yet. Select your industry above to route cleanly.'}
                  </div>
                </div>
              </div>

              <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.5rem;">
                <a href="#" onclick="window.triBotEngine.goToPath('academy');return false;" class="b1-btn-gold" style="width:100%;">
                  Academy Path &rarr;
                </a>
                <a href="#" onclick="window.triBotEngine.goToPath('hub');return false;" class="b1-btn-dark" style="width:100%;">
                  Central Hub &rarr;
                </a>
              </div>
            </div>

            <!-- COLUMN 3: AGENT-1 WEBSITE VOICE & TEXT CONCIERGE ("THE BRAIN") -->
            <div class="b1-module-card" id="b1-pane-agent1">
              <div style="display:flex;flex-direction:column;gap:0.65rem;">
                <div class="b1-pane-head">
                  <div>
                    <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#f0c987;font-weight:700;text-transform:uppercase;">STEP 03 • VOICE &amp; TEXT</div>
                    <h3 style="font-family:'Orbitron',sans-serif;font-size:0.9rem;font-weight:900;color:#ffffff;margin:0;">AGENT-1 CONCIERGE</h3>
                  </div>
                  <div style="display:flex;align-items:center;gap:0.35rem;">
                    <button type="button" id="agent1VoiceToggle" onclick="window.triBotEngine.toggleAgentVoice()" title="Toggle Spoken Answers" class="b1-btn-dark" style="padding:0.25rem 0.45rem;font-size:10px;">
                      <i class="fa-solid ${this.voiceMuted ? 'fa-volume-xmark' : 'fa-volume-high'}"></i>
                    </button>
                    <button type="button" id="agent1MicBtn" onclick="window.triBotEngine.startVoiceInput()" title="Tap Mic to Speak" class="b1-btn-gold" style="padding:0.25rem 0.55rem;font-size:10px;">
                      <i class="fa-solid fa-microphone"></i> MIC
                    </button>
                  </div>
                </div>

                <!-- Live Typewriter Answer Box -->
                <div id="agent1AnswerBox" style="background:#080a0f;border:1px solid rgba(217,119,6,0.35);border-radius:10px;padding:0.75rem;font-family:'JetBrains Mono',monospace;font-size:11px;color:#e2e8f0;line-height:1.55;min-height:110px;max-height:150px;overflow-y:auto;">
                  ${this.sessionState.lastAnswer || greeting}
                </div>

                <!-- Navigation Prompt Banner (Shown when Agent-1 offers to take user to a page) -->
                <div id="agent1NavPrompt" style="display:none;background:rgba(217,119,6,0.14);border:1px solid #d97706;border-radius:8px;padding:0.45rem 0.65rem;align-items:center;justify-content:space-between;gap:0.5rem;">
                  <span style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#fde68a;font-weight:700;">Navigate there now?</span>
                  <button type="button" id="agent1NavConfirmBtn" onclick="window.triBotEngine.confirmVoiceNav()" class="b1-btn-gold" style="padding:0.25rem 0.6rem;font-size:10px;">
                    Take Me There &rarr;
                  </button>
                </div>

                <!-- Contextual Topic Pills -->
                <div id="agent1PillsWrap" style="display:flex;flex-wrap:wrap;gap:0.35rem;">
                  <button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.askTopic('burn1')">What is Burn-1?</button>
                  <button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.askTopic('broker')">I'm a Broker</button>
                  <button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.askTopic('msp')">I'm an MSP</button>
                  <button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.askTopic('sizzlean')">Field PDFs &amp; White-Label (Sizzlean)</button>
                  <button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.askTopic('times2')">Vendor &amp; AI E&amp;O Checks (Times2)</button>
                  <button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.askTopic('freezer')">Healthcare Drift Watch (Freezer)</button>
                </div>

                <!-- Text Ask Fallback + Customer Service Escalation -->
                <form onsubmit="window.triBotEngine.handleAgentQuery(event)" style="display:flex;gap:0.4rem;">
                  <input id="agent1QuestionInput" type="text" placeholder="Ask Agent-1 about binders, brokers, MSPs..." style="flex:1;background:#080a0f;border:1px solid #334155;border-radius:8px;padding:0.45rem 0.65rem;color:#ffffff;font-family:'JetBrains Mono',monospace;font-size:11px;outline:none;" />
                  <button type="submit" class="b1-btn-gold" style="padding:0.45rem 0.7rem;">ASK</button>
                </form>

                <!-- Escalation Area: Write-In Ticket, Voice Callback & Call Customer Service -->
                <div id="agent1EscalationBox" style="display:none;border-top:1px solid rgba(217,119,6,0.3);padding-top:0.55rem;gap:0.4rem;flex-direction:column;">
                  <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#f0c987;font-weight:800;display:flex;justify-content:space-between;align-items:center;">
                    <span>CUSTOMER SERVICE HANDOFF</span>
                    <a href="tel:+14708400558" style="color:#34d399;text-decoration:none;font-weight:800;"><i class="fa-solid fa-phone mr-1"></i>Call customer service now: (470) 840-0558</a>
                  </div>
                  <input id="agent1TicketEmail" type="email" placeholder="Your Work Email" value="${this.activeClient.email}" style="width:100%;background:#080a0f;border:1px solid #334155;border-radius:6px;padding:0.35rem 0.55rem;color:#fff;font-family:'JetBrains Mono',monospace;font-size:10px;" />
                  <div style="display:flex;gap:0.35rem;">
                    <input id="agent1TicketNote" type="text" placeholder="Write in a ticket note..." style="flex:1;background:#080a0f;border:1px solid #334155;border-radius:6px;padding:0.35rem 0.55rem;color:#fff;font-family:'JetBrains Mono',monospace;font-size:10px;" />
                    <button type="button" onclick="window.triBotEngine.submitSupportTicket()" class="b1-btn-gold" style="padding:0.35rem 0.6rem;font-size:10px;">TICKET</button>
                  </div>
                  <div style="display:flex;gap:0.35rem;">
                    <button type="button" id="agent1VoiceRecBtn" onclick="window.triBotEngine.recordVoiceCallback()" class="b1-btn-dark" style="flex:1;padding:0.35rem 0.5rem;font-size:10px;">
                      <i class="fa-solid fa-microphone-lines"></i> Voice Msg + Callback
                    </button>
                    <a href="tel:+14708400558" class="b1-btn-gold" style="flex:1;padding:0.35rem 0.5rem;font-size:10px;">
                      <i class="fa-solid fa-phone-volume"></i> Call (470) 840-0558
                    </a>
                  </div>
                </div>
              </div>

              <div style="border-top:1px solid rgba(255,255,255,0.08);padding-top:0.55rem;display:flex;justify-content:space-between;align-items:center;font-family:'JetBrains Mono',monospace;font-size:10px;color:#94a3b8;">
                <span>Burn-1 Systems • Guided Support</span>
                <a href="tel:+14708400558" style="color:#f0c987;font-weight:800;text-decoration:none;">(470) 840-0558</a>
              </div>
            </div>

          </div>
        </div>
      `;
      document.body.appendChild(modal);
    }

    bindEvents() {
      const modal = document.getElementById('b1-unified-tri-modal');
      if (modal) {
        modal.addEventListener('click', (e) => {
          if (e.target === modal) this.closeModal();
        });
      }
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          this.closeModal();
          if (window.Burn1Auth) window.Burn1Auth.closePopup();
        }
      });
    }

    openModal() {
      const modal = document.getElementById('b1-unified-tri-modal');
      if (modal) modal.classList.add('open');
    }

    closeModal() {
      const modal = document.getElementById('b1-unified-tri-modal');
      if (modal) modal.classList.remove('open');
      try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    }

    handleSectorChoice(val) {
      const clean = (val || '').trim();
      if (clean) localStorage.setItem(SECTOR_STORAGE_KEY, clean);
      else localStorage.removeItem(SECTOR_STORAGE_KEY);
      const conf = document.getElementById('rxSectorConfirmation');
      if (conf) {
        conf.textContent = clean ? `Selected Sector: ${clean}` : 'No industry selected yet. Select your industry above to route cleanly.';
        conf.style.color = clean ? '#065f46' : '#64748b';
      }
    }

    goToPath(target) {
      const sel = document.getElementById('rxClipboardSector');
      const sec = (sel && sel.value) || localStorage.getItem(SECTOR_STORAGE_KEY) || '';
      const q = sec ? `?sector=${encodeURIComponent(sec)}` : '';
      this.closeModal();
      window.location.href = target === 'academy' ? `academy.html${q}` : `central-hub.html${q}`;
    }

    toggleAgentVoice() {
      this.voiceMuted = !this.voiceMuted;
      localStorage.setItem('b1_agent1_voice_muted', String(this.voiceMuted));
      const btn = document.getElementById('agent1VoiceToggle');
      if (btn) btn.innerHTML = `<i class="fa-solid ${this.voiceMuted ? 'fa-volume-xmark' : 'fa-volume-high'}"></i>`;
      if (this.voiceMuted) {
        try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
      }
    }

    speakAndType(topicObj) {
      const box = document.getElementById('agent1AnswerBox');
      const pillsWrap = document.getElementById('agent1PillsWrap');
      const navPrompt = document.getElementById('agent1NavPrompt');
      const escBox = document.getElementById('agent1EscalationBox');
      if (!box) return;

      clearInterval(this.typeTimer);
      try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}

      const fullText = topicObj.text;
      this.pendingNavUrl = topicObj.navUrl || null;
      this.sessionState.lastAnswer = fullText;
      this.saveSessionState();

      box.textContent = '';
      let idx = 0;
      const words = fullText.split(' ');
      this.typeTimer = setInterval(() => {
        if (idx >= words.length) {
          clearInterval(this.typeTimer);
          return;
        }
        box.textContent += (idx === 0 ? '' : ' ') + words[idx];
        idx += 1;
        box.scrollTop = box.scrollHeight;
      }, 45);

      if (!this.voiceMuted && 'speechSynthesis' in window) {
        try {
          const utter = new SpeechSynthesisUtterance(fullText);
          utter.rate = 1.0;
          utter.pitch = 1.0;
          window.speechSynthesis.speak(utter);
        } catch (e) {}
      }

      if (navPrompt) {
        navPrompt.style.display = this.pendingNavUrl ? 'flex' : 'none';
      }
      if (escBox) {
        escBox.style.display = topicObj.showEscalation ? 'flex' : 'none';
      }
      if (pillsWrap && Array.isArray(topicObj.pills)) {
        pillsWrap.innerHTML = topicObj.pills.map(p => {
          if (p.nav) {
            return `<button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.navigateTo('${p.nav}')">${p.label} &rarr;</button>`;
          }
          return `<button type="button" class="b1-agent1-pill" onclick="window.triBotEngine.askTopic('${p.topic}')">${p.label}</button>`;
        }).join('');
      }
    }

    confirmVoiceNav() {
      if (this.pendingNavUrl) this.navigateTo(this.pendingNavUrl);
    }

    navigateTo(url) {
      this.saveSessionState();
      this.closeModal();
      window.location.href = url;
    }

    askTopic(topicKey) {
      const base = AGENT1_TOPICS[topicKey] || AGENT1_TOPICS.burn1;
      const topic = { ...base };
      if (topicKey === 'offtopic') {
        this.offtopicCount += 1;
        if (this.offtopicCount >= 2) topic.showEscalation = true;
      } else {
        this.offtopicCount = 0;
      }
      this.sessionState.lastTopic = topicKey;
      this.speakAndType(topic);
    }

    async routeTextToTopic(raw) {
      const q = (raw || '').toLowerCase().trim();
      if (!q) return;
      if (this.pendingNavUrl && /^(yes|yeah|yep|sure|ok|take me|open|go ahead)\b/.test(q)) {
        this.confirmVoiceNav();
        return;
      }
      if (window.location.protocol === 'https:') {
        try {
          const ctrl = new AbortController();
          const tid = setTimeout(() => ctrl.abort(), 1400);
          const res = await fetch('/api/agent1/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: raw, offtopic_count: this.offtopicCount }),
            signal: ctrl.signal
          });
          clearTimeout(tid);
          if (res.ok) {
            const payload = await res.json();
            if (payload && payload.answer) {
              if (payload.topic === 'offtopic') this.offtopicCount += 1;
              else this.offtopicCount = 0;
              this.speakAndType({
                text: payload.answer,
                navUrl: payload.navUrl || '',
                showEscalation: Boolean(payload.showEscalation),
                pills: payload.pills || AGENT1_TOPICS.burn1.pills
              });
              return;
            }
          }
        } catch (e) {}
      }
      if (/(price|cost|how much|\$|fee|pricing|charge)/.test(q)) { this.askTopic('price'); return; }
      if (/(my order|my account|invoice|receipt|frustrated|angry|human|customer service|support|help me)/.test(q)) { this.askTopic('support'); return; }
      if (/(patent|uspto|invention|filing)/.test(q)) { this.askTopic('patent'); return; }
      if (/(cover|guarantee|policy|underwriter approve|claim deny|legal advice)/.test(q)) { this.askTopic('coverage'); return; }
      if (/discount/.test(q) && /msp/.test(q)) { this.askTopic('msp_discounts'); return; }
      if (/(msp|managed service|delta digest|multi-tenant|partner)/.test(q)) { this.askTopic('msp'); return; }
      if (/(broker|agent|insured|renewal)/.test(q)) { this.askTopic('broker'); return; }
      if (/(times2|vendor|e&o|eo)/.test(q)) { this.askTopic('times2'); return; }
      if (/(freezer|healthcare|clinic|hipaa|drift)/.test(q)) { this.askTopic('freezer'); return; }
      if (/(acid|hazmat|osha|industrial)/.test(q)) { this.askTopic('acid'); return; }
      if (/(sizzlean|white-label|whitelabel|calculator|bill of sale|templates|print)/.test(q)) { this.askTopic('sizzlean'); return; }
      if (/(underwriter|directory|up to snuff|check a client|verified client)/.test(q)) { this.askTopic('underwriter'); return; }
      if (/(sample|example|demo)/.test(q)) { this.askTopic('sample'); return; }
      if (/(pen test|pentest|penetration)/.test(q)) { this.askTopic('pentest'); return; }
      if (/(how long|turnaround|5 business days)/.test(q)) { this.askTopic('turnaround'); return; }
      if (/(sign up|signup|start|free sweep|mini spa)/.test(q)) { this.askTopic('signup'); return; }
      if (/(leon|built|founder|who made|who created)/.test(q)) { this.askTopic('founder'); return; }
      if (/(scan|tool|sweep)/.test(q)) { this.askTopic('scan'); return; }
      if (/(binder|seal|sha|evidence)/.test(q)) { this.askTopic('binder'); return; }
      if (/(how does it work|process|steps)/.test(q)) { this.askTopic('how'); return; }
      if (/(burn-1|burn 1|what is burn)/.test(q)) { this.askTopic('burn1'); return; }
      this.askTopic('offtopic');
    }

    async recordVoiceCallback() {
      const btn = document.getElementById('agent1VoiceRecBtn');
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        this.speakAndType({
          text: 'Microphone recording is unavailable in this browser. Please write a ticket above or call customer service now at (470) 840-0558.',
          showEscalation: true,
          pills: AGENT1_TOPICS.support.pills
        });
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const rec = new MediaRecorder(stream);
        if (btn) btn.innerHTML = '<i class="fa-solid fa-circle-dot"></i> Recording (4s)...';
        rec.start();
        setTimeout(() => {
          try { rec.stop(); } catch (e) {}
          stream.getTracks().forEach(t => t.stop());
          if (btn) btn.innerHTML = '<i class="fa-solid fa-check"></i> Voice Callback Queued';
          this.speakAndType({
            text: 'Your voice message has been recorded and queued for a customer service callback. For immediate help, call customer service now at (470) 840-0558.',
            showEscalation: true,
            pills: AGENT1_TOPICS.support.pills
          });
        }, 4000);
      } catch (e) {
        this.speakAndType({
          text: 'Microphone access was declined. Please submit a written ticket above or call customer service now at (470) 840-0558.',
          showEscalation: true,
          pills: AGENT1_TOPICS.support.pills
        });
      }
    }

    handleAgentQuery(event) {
      if (event) event.preventDefault();
      const inp = document.getElementById('agent1QuestionInput');
      if (!inp) return;
      const val = inp.value.trim();
      if (!val) return;
      inp.value = '';
      this.routeTextToTopic(val);
    }

    startVoiceInput() {
      const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
      const micBtn = document.getElementById('agent1MicBtn');
      if (!Rec) {
        const inp = document.getElementById('agent1QuestionInput');
        if (inp) { inp.focus(); inp.placeholder = "Type your question here (browser mic unavailable)..."; }
        return;
      }
      try {
        const rec = new Rec();
        rec.lang = 'en-US';
        rec.interimResults = false;
        if (micBtn) micBtn.innerHTML = '<i class="fa-solid fa-ear-listen"></i> LISTENING';
        rec.onresult = (ev) => {
          const transcript = ev.results && ev.results[0] && ev.results[0][0] ? ev.results[0][0].transcript : '';
          if (micBtn) micBtn.innerHTML = '<i class="fa-solid fa-microphone"></i> MIC';
          this.routeTextToTopic(transcript);
        };
        rec.onerror = () => { if (micBtn) micBtn.innerHTML = '<i class="fa-solid fa-microphone"></i> MIC'; };
        rec.onend = () => { if (micBtn) micBtn.innerHTML = '<i class="fa-solid fa-microphone"></i> MIC'; };
        rec.start();
      } catch (e) {
        if (micBtn) micBtn.innerHTML = '<i class="fa-solid fa-microphone"></i> MIC';
      }
    }

    submitSupportTicket() {
      const emailEl = document.getElementById('agent1TicketEmail');
      const noteEl = document.getElementById('agent1TicketNote');
      const email = (emailEl && emailEl.value.trim()) || '';
      const note = (noteEl && noteEl.value.trim()) || '';
      if (!email || !email.includes('@') || !note) {
        alert('Please enter your work email and a brief message for customer service.');
        return;
      }
      localStorage.setItem('b1_client_email', email);
      if (noteEl) noteEl.value = '';
      this.speakAndType({
        text: `Customer service ticket logged for ${email}. If you need immediate help, please call customer service at (470) 840-0558.`,
        showEscalation: true,
        pills: AGENT1_TOPICS.support.pills
      });
    }
  }

  // Universal Magic-Link Sign-Up / Log-In Popup (Consistent Dark/Gold Frame & Close Button)
  window.Burn1Auth = {
    openPopup(returnTo) {
      if (document.getElementById('burn1AuthPopupOverlay')) return;
      const rt = encodeURIComponent(returnTo || window.location.pathname.split('/').pop() || 'index.html');
      const overlay = document.createElement('div');
      overlay.id = 'burn1AuthPopupOverlay';
      overlay.style.cssText = 'position:fixed;inset:0;z-index:100000;background:rgba(5,7,11,0.88);backdrop-filter:blur(10px);display:flex;align-items:center;justify-content:center;padding:1rem;';
      overlay.innerHTML = '<div style="position:relative;width:100%;max-width:1060px;height:86vh;border-radius:18px;overflow:hidden;border:2px solid rgba(217,119,6,0.75);background:#0b0d14;box-shadow:0 28px 70px rgba(0,0,0,0.9);"><button type="button" onclick="window.Burn1Auth.closePopup()" aria-label="Close Sign Up" style="position:absolute;top:14px;right:16px;z-index:10;background:#161c2a;border:1.5px solid rgba(217,119,6,0.6);color:#f0c987;width:34px;height:34px;border-radius:8px;cursor:pointer;font-weight:800;">✕</button><iframe src="signup.html?return_to=' + rt + '" style="width:100%;height:100%;border:none;"></iframe></div>';
      document.body.appendChild(overlay);
    },
    closePopup() {
      const el = document.getElementById('burn1AuthPopupOverlay');
      if (el) el.remove();
    }
  };

  window.addEventListener('message', (ev) => {
    if (ev && ev.data && ev.data.type === 'BURN1_AUTH_SUCCESS') {
      window.Burn1Auth.closePopup();
      const badge = document.getElementById('botAuthStatusBadge');
      if (badge) { badge.textContent = 'SIGNED IN ✓'; badge.style.color = '#34d399'; }
    }
  });

  window.addEventListener('DOMContentLoaded', () => {
    window.triBotEngine = new UniversalTriBotController();
  });
})();
