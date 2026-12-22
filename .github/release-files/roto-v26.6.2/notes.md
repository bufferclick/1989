# 1989 ROTO · website 26.6.2

**Continue with GitHub** replaces both username/password forms. First sign-in creates a private UID-keyed profile in Firebase; returning sign-in uses the same GitHub account ID. No extra GitHub scopes, separate registration, or client-side role grants. Downloads and catalogue browsing still work signed out.

[Demo Auth/Realtime Database browser and moderation checks](https://github.com/bufferclick/1989/actions/runs/51139564762) · [Production checklist and rules](https://github.com/bufferclick/1989/blob/roto-v26.6.2/1989roto/ops/FIREBASE.md). The project's public Web SDK config is included. This release does not deploy Pages, authorize an OAuth domain, deploy Functions/rules, or verify production consent.

The ZIP is a standalone, 18-file runtime export, with `index.html` at the root. For the existing mixed Pages/source repo, use the separate [Site Care 26.6.2 Windows EXE](https://github.com/bufferclick/1989/releases/tag/site-care-v26.6.2) to propose the coordinated site and backend source update. No operator tools, OAuth secrets or game APK in the ZIP. The included Android **manager** is unchanged at v26.6.
