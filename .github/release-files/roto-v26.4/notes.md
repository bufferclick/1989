**1989 ROTO · V26.4**

[See the file archive](https://github.com/bufferclick/1989/releases/download/roto-v26.4/1989roto-preview.png) · [Complete website](https://github.com/bufferclick/1989/releases/download/roto-v26.4/1989roto-26.4.zip) · [Standalone downloads index](https://github.com/bufferclick/1989/releases/download/roto-v26.4/downloads.html)

The companion now uses an early-2010s download-board layout: charcoal masthead, silver navigation tabs, striped file tables and underlined file names. The catalogue, guide, announcements, creator and staff pages, mobile publisher and downloads index share the same skin. The PNG is a browser capture of the actual homepage with the community service offline; the first-party links remain functional.

The ZIP contains **75 files**. **`index.html` is at the archive root**, alongside `app.js`, `archive.css`, `CNAME`, `.nojekyll` and `admin/index.html` — not inside a `dist/`, `root/` or `1989roto/` wrapper. The built files are ready for Pages at **/(root)**. Included sources can rebuild the same layout.

Tested at 320, 390, 768 and 1280 px, including search/filter, network failure and retry, direct `/admin/`, local download bytes, and first-party downloads without JavaScript. Auth and moderation require configured Firebase services. The optional phone-local publisher uses GitHub CLI on-device; never paste an access token into the page.

This is a files release, **not** a commit to `bufferclick/1989roto` or a Firebase deployment. [Android app and motion recording](https://github.com/bufferclick/1989/releases/tag/v26.4).
