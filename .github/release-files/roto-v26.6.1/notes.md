# 1989 ROTO · website 26.6.1

Web-only update for **1989.ro.to**. The root is the downloads board, `/mods/` is the catalogue and `/account/` is the creator account page. The board keeps the **same** v26.6 Android manager. This is **not a new or fixed game APK**.

The account page takes a 4–15 character username and a password with optional Show/Hide. Firebase Auth owns the credentials; a private RTDB profile is keyed by UID. [Verified browser flow with demo Firebase emulators](https://github.com/bufferclick/1989/actions/runs/51128651659). The public Web app config in this ZIP is intentionally unconfigured; a ZIP download does not enable production Auth. Deploy the backend and rules first. [Operator checklist](https://github.com/bufferclick/1989/blob/a20c4e34d6b41591cd947718210558115ad23733/1989roto/ops/FIREBASE.md).

18 public runtime files, with `index.html` at the ZIP root. No publisher, repository cleaner, backend source, Firebase admin key or game APK. If you maintain the existing mixed source/Pages repository, use the separate [Windows Site Care utility](https://github.com/bufferclick/1989/releases/tag/site-care-v26.6.1) to propose its scoped changes instead of overwriting your repo/config with the standalone ZIP. No Pages or Firebase deployment is performed by this release.
