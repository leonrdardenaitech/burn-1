/**
 * Burn-1 Cosmo SSO & Ultra Bar Wiring Bridge
 * Scope: Floor 3 Login / Sign-Up Module (burn-1.com <-> leonrdarden.com)
 *
 * Provides:
 *  1. window.Burn1Cosmo session / JWT context
 *  2. Biometric Airlock V2 hook (cinematic-onboarding-v2-preview.html / Universal Sign-In Modal)
 *  3. 60s ?sso_token= cross-domain handoff helper targeting Droplet 129.212.176.154 (/auth/verify)
 *  4. 5-shelf Ultra Bar state stub (SIZZLE, COOK, FRY, CHEMICAL BURN, REVIEWS & SIGN-OFF)
 */
(function (global) {
  'use strict';

  const DEFAULT_DROPLET_ORIGIN = 'http://129.212.176.154';
  const AUTH_VERIFY_PATH = '/auth/verify';
  const AUTH_LOGIN_PATH = '/auth/login';
  const AUTH_REFRESH_PATH = '/auth/refresh';
  const SSO_TOKEN_TTL_MS = 60 * 1000; // 60-second cross-domain handoff window
  const STORAGE_KEY = 'burn1_cosmo_session_v2';
  const ULTRABAR_STORAGE_KEY = 'burn1_ultrabar_state_v2';

  const ULTRA_BAR_SHELVES = [
    'SIZZLE',
    'COOK',
    'FRY',
    'CHEMICAL BURN',
    'REVIEWS & SIGN-OFF',
  ];

  // Safe storage wrapper with in-memory fallback
  const memoryStore = {};
  function readStore(key) {
    try {
      const raw = global.sessionStorage.getItem(key);
      return raw ? JSON.parse(raw) : null;
    } catch (_err) {
      return memoryStore[key] || null;
    }
  }

  function writeStore(key, value) {
    memoryStore[key] = value;
    try {
      if (value === null || value === undefined) {
        global.sessionStorage.removeItem(key);
      } else {
        global.sessionStorage.setItem(key, JSON.stringify(value));
      }
    } catch (_err) {
      // Ignore storage quota/sandbox errors; in-memory store remains active
    }
  }

  function decodeJwtPayload(token) {
    if (!token || typeof token !== 'string') return null;
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    try {
      const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
      const padded = base64 + '='.repeat((4 - (base64.length % 4)) % 4);
      const json = atob(padded);
      return JSON.parse(json);
    } catch (_err) {
      return null;
    }
  }

  function createDefaultUltraBarState() {
    const shelves = {};
    ULTRA_BAR_SHELVES.forEach((name, idx) => {
      shelves[name] = {
        index: idx + 1,
        label: name,
        status: 'locked', // 'locked' | 'active' | 'attested' | 'sealed'
        controlsChecked: [],
        sha256Digest: null,
        updatedAt: null,
      };
    });
    return {
      domain: null,
      frameworks: ['CIS v8.1', 'NIST CSF 2.0'],
      activeShelf: 'SIZZLE',
      shelves,
      lastSyncedAt: null,
    };
  }

  function emitEvent(name, detail) {
    if (typeof global.CustomEvent === 'function' && global.document) {
      global.document.dispatchEvent(new global.CustomEvent(name, { detail }));
    }
  }

  function getDropletOrigin() {
    if (global.BURN1_AUTH_ORIGIN) {
      return global.BURN1_AUTH_ORIGIN.replace(/\/+$/, '');
    }
    if (global.location && global.location.protocol === 'https:') {
      return `${global.location.origin}/api`;
    }
    return DEFAULT_DROPLET_ORIGIN.replace(/\/+$/, '');
  }

  const Burn1Cosmo = {
    version: '2.0.0',

    config: {
      get dropletOrigin() {
        return getDropletOrigin();
      },
      verifyEndpoint: AUTH_VERIFY_PATH,
      loginEndpoint: AUTH_LOGIN_PATH,
      refreshEndpoint: AUTH_REFRESH_PATH,
      ssoTokenTtlMs: SSO_TOKEN_TTL_MS,
      allowedDomains: [
        'leonrdarden.com',
        'burn-1.com',
        'anergi.io',
        'samples.burn-1.com',
      ],
    },

    /* -------------------------------------------------------
     * 1. Session & JWT Context
     * ------------------------------------------------------- */
    getSession() {
      const stored = readStore(STORAGE_KEY);
      if (!stored) return null;
      if (stored.expiresAt && Date.now() >= stored.expiresAt) {
        this.clearSession();
        return null;
      }
      return stored;
    },

    setSession(sessionData) {
      if (!sessionData || !sessionData.jwt) {
        throw new Error('Burn1Cosmo.setSession requires a valid jwt.');
      }
      const claims = decodeJwtPayload(sessionData.jwt) || {};
      const expMs = claims.exp
        ? claims.exp * 1000
        : sessionData.expiresAt || Date.now() + 60 * 60 * 1000;

      const normalized = {
        jwt: sessionData.jwt,
        userId: sessionData.userId || claims.sub || null,
        email: sessionData.email || claims.email || null,
        role: sessionData.role || claims.role || 'operator',
        rbacClaims: sessionData.rbacClaims || claims.rbac || [],
        airlockVerified: Boolean(sessionData.airlockVerified),
        issuedAt: Date.now(),
        expiresAt: expMs,
      };
      writeStore(STORAGE_KEY, normalized);
      emitEvent('burn1:session-updated', normalized);
      return normalized;
    },

    clearSession() {
      writeStore(STORAGE_KEY, null);
      emitEvent('burn1:session-cleared', null);
    },

    isAuthenticated() {
      const session = this.getSession();
      return Boolean(session && session.jwt && session.expiresAt > Date.now());
    },

    decodeJwtPayload,

    /* -------------------------------------------------------
     * 2. Biometric Airlock V2 Hook
     * ------------------------------------------------------- */
    biometricAirlockV2: {
      initialized: false,

      init(options = {}) {
        this.initialized = true;
        const doc = global.document;
        if (!doc) return;

        const form = doc.querySelector(options.formSelector || 'form[onsubmit*="handleAuthSubmit"]');
        if (form && !form.dataset.burn1Wired) {
          form.dataset.burn1Wired = 'true';
        }
        emitEvent('burn1:airlock-ready', { version: '2.0' });
      },

      async verifyAirlock({ email, webAuthnAssertion = null } = {}) {
        if (!email) {
          throw new Error('Operator email is required for Biometric Airlock V2.');
        }
        const endpoint = `${getDropletOrigin()}${AUTH_LOGIN_PATH}`;
        const response = await fetch(endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email,
            airlock_version: 'v2',
            webauthn_assertion: webAuthnAssertion,
          }),
        });

        if (!response.ok) {
          throw new Error(`Airlock verification failed (${response.status})`);
        }

        const payload = await response.json();
        const session = Burn1Cosmo.setSession({
          jwt: payload.access_token || payload.jwt,
          userId: payload.user_id,
          email,
          role: payload.role,
          rbacClaims: payload.rbac_claims,
          airlockVerified: true,
        });

        emitEvent('burn1:airlock-verified', session);
        return session;
      },

      requireAuthOrRedirect(loginUrl = 'cinematic-onboarding-v2-preview.html') {
        if (Burn1Cosmo.isAuthenticated()) {
          return true;
        }
        const doc = global.document;
        const modal = doc && doc.getElementById('hud-modal');
        if (modal) {
          modal.classList.add('active');
          return false;
        }
        if (global.location && loginUrl) {
          global.location.href = loginUrl;
        }
        return false;
      },
    },

    /* -------------------------------------------------------
     * 3. 60s ?sso_token= Cross-Domain Handoff Helper
     * ------------------------------------------------------- */
    sso: {
      async verifyIncomingToken(searchString) {
        const query =
          typeof searchString === 'string'
            ? searchString
            : (global.location && global.location.search) || '';
        const params = new URLSearchParams(query);
        const ssoToken = params.get('sso_token');
        if (!ssoToken) return null;

        const endpoint = `${getDropletOrigin()}${AUTH_VERIFY_PATH}`;
        const response = await fetch(endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ sso_token: ssoToken }),
        });

        if (!response.ok) {
          throw new Error(`SSO token verification failed (${response.status})`);
        }

        const data = await response.json();
        const session = Burn1Cosmo.setSession({
          jwt: data.access_token || data.jwt,
          userId: data.user_id,
          email: data.email,
          role: data.role,
          rbacClaims: data.rbac_claims,
          airlockVerified: Boolean(data.airlock_verified ?? true),
        });

        // Strip ?sso_token= from URL so short-lived tokens do not remain in history
        if (global.history && global.history.replaceState && global.location) {
          params.delete('sso_token');
          const cleanQuery = params.toString();
          const cleanUrl =
            global.location.pathname +
            (cleanQuery ? `?${cleanQuery}` : '') +
            (global.location.hash || '');
          global.history.replaceState(null, '', cleanUrl);
        }

        emitEvent('burn1:sso-verified', session);
        return session;
      },

      buildHandoffUrl(targetUrl, ssoToken) {
        if (!targetUrl || !ssoToken) {
          throw new Error('targetUrl and ssoToken are required for SSO handoff.');
        }
        const url = new URL(targetUrl, global.location ? global.location.origin : 'https://leonrdarden.com');
        url.searchParams.set('sso_token', ssoToken);
        return url.toString();
      },

      async handoffTo(targetUrl) {
        const session = Burn1Cosmo.getSession();
        if (!session || !session.jwt) {
          throw new Error('Cannot perform SSO handoff without an active Burn1Cosmo session.');
        }

        const endpoint = `${getDropletOrigin()}${AUTH_VERIFY_PATH}`;
        const response = await fetch(endpoint, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${session.jwt}`,
          },
          body: JSON.stringify({
            intent: 'issue_sso_handoff',
            ttl_seconds: 60,
            target_url: targetUrl,
          }),
        });

        if (!response.ok) {
          throw new Error(`Unable to issue 60s SSO token (${response.status})`);
        }

        const data = await response.json();
        const handoffToken = data.sso_token;
        const expiresAt = Date.now() + SSO_TOKEN_TTL_MS;
        const handoffUrl = this.buildHandoffUrl(targetUrl, handoffToken);

        emitEvent('burn1:sso-handoff-ready', { handoffUrl, expiresAt });
        return { handoffUrl, expiresAt };
      },
    },

    /* -------------------------------------------------------
     * 4. 5-Shelf Ultra Bar State Stub
     * ------------------------------------------------------- */
    ultraBar: {
      SHELVES: ULTRA_BAR_SHELVES.slice(),

      getState() {
        const saved = readStore(ULTRABAR_STORAGE_KEY);
        if (saved && saved.shelves) return saved;
        const initial = createDefaultUltraBarState();
        writeStore(ULTRABAR_STORAGE_KEY, initial);
        return initial;
      },

      setDomain(domain) {
        const state = this.getState();
        state.domain = domain ? String(domain).trim() : null;
        if (state.domain && state.shelves.SIZZLE.status === 'locked') {
          state.shelves.SIZZLE.status = 'active';
          state.shelves.SIZZLE.updatedAt = new Date().toISOString();
        }
        writeStore(ULTRABAR_STORAGE_KEY, state);
        emitEvent('burn1:ultrabar-updated', state);
        return state;
      },

      activateShelf(shelfKey) {
        if (!ULTRA_BAR_SHELVES.includes(shelfKey)) {
          throw new Error(`Unknown Ultra Bar shelf: ${shelfKey}`);
        }
        const state = this.getState();
        state.activeShelf = shelfKey;
        if (state.shelves[shelfKey].status === 'locked') {
          state.shelves[shelfKey].status = 'active';
        }
        state.shelves[shelfKey].updatedAt = new Date().toISOString();
        writeStore(ULTRABAR_STORAGE_KEY, state);
        emitEvent('burn1:ultrabar-updated', state);
        return state;
      },

      attestShelf(shelfKey, { controlsChecked = [], sha256Digest = null, seal = false } = {}) {
        if (!ULTRA_BAR_SHELVES.includes(shelfKey)) {
          throw new Error(`Unknown Ultra Bar shelf: ${shelfKey}`);
        }
        const state = this.getState();
        const shelf = state.shelves[shelfKey];
        shelf.controlsChecked = Array.isArray(controlsChecked) ? controlsChecked.slice() : [];
        shelf.sha256Digest = sha256Digest;
        shelf.status = seal ? 'sealed' : 'attested';
        shelf.updatedAt = new Date().toISOString();

        writeStore(ULTRABAR_STORAGE_KEY, state);
        emitEvent('burn1:ultrabar-updated', state);
        return state;
      },

      getCompletionRatio() {
        const state = this.getState();
        const completed = ULTRA_BAR_SHELVES.filter((key) => {
          const status = state.shelves[key].status;
          return status === 'attested' || status === 'sealed';
        }).length;
        return completed / ULTRA_BAR_SHELVES.length;
      },

      async syncToDroplet(endpointPath = '/api/ultrabar/state') {
        const state = this.getState();
        const session = Burn1Cosmo.getSession();
        const headers = { 'Content-Type': 'application/json' };
        if (session && session.jwt) {
          headers.Authorization = `Bearer ${session.jwt}`;
        }

        const origin = getDropletOrigin();
        const normalizedPath = origin.endsWith('/api') && endpointPath.startsWith('/api/')
          ? endpointPath.slice(4)
          : endpointPath;

        const response = await fetch(`${origin}${normalizedPath}`, {
          method: 'POST',
          headers,
          body: JSON.stringify(state),
        });

        if (!response.ok) {
          throw new Error(`Ultra Bar sync failed (${response.status})`);
        }

        state.lastSyncedAt = new Date().toISOString();
        writeStore(ULTRABAR_STORAGE_KEY, state);
        emitEvent('burn1:ultrabar-synced', state);
        return state;
      },
    },
  };

  global.Burn1Cosmo = Burn1Cosmo;

  if (global.document) {
    global.document.addEventListener('DOMContentLoaded', () => {
      Burn1Cosmo.biometricAirlockV2.init();
      // Non-blocking check for incoming 60s ?sso_token=
      if (global.location && global.location.search && global.location.search.includes('sso_token=')) {
        Burn1Cosmo.sso.verifyIncomingToken().catch((err) => {
          if (global.console && global.console.warn) {
            global.console.warn('[Burn1Cosmo] Incoming SSO token verification deferred:', err.message);
          }
        });
      }
    });
  }
})(typeof window !== 'undefined' ? window : globalThis);
