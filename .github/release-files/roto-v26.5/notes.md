# 1989 ROTO · V26.5 public website

[Download the root-ready website ZIP](https://github.com/bufferclick/1989/releases/download/roto-v26.5/1989roto-26.5.zip). **18 files** — no `publisher.html`, templates, sources, build tools, backend or operator kit. The ZIP includes the publicly distributable downloads: the signed 1989 Android preview, Windows x64 ROTO compiler and original *Legacy: Granny* data package. It does not contain the Granny game. A Windows **manager** is planned, not available.

Extract directly at the site root. `/` is Downloads, `/mods/` is the catalogue and `/account/` is for creator profiles. The first-party downloads work without Firebase or JavaScript. The private moderation interface still requires server authorization. On an existing Pages site, use the clean public tree as the deployment artifact so that obsolete files from earlier versions aren't still served.

The Android APK and feed in the ZIP match the [verified Android release](https://github.com/bufferclick/1989/releases/tag/v26.5). This edition has a one-build signer and is **preview**, not an in-place upgrade for V26.4. Automatic delivery requires a deployed stable same-signer feed.

Firebase Auth handles passwords. Sign-in checks the saved RTDB profile for that user's UID. Production accounts still require the public Firebase web-app configuration and deployed Auth/Functions/Rules. This files release **does not change** `bufferclick/1989roto`, Pages or Firebase.
