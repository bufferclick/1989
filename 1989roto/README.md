<p align="center"><img src="web/public/art/sigil.svg" width="80" height="80" alt="1989 logo"></p>
<h1 align="center">1989 Mod Catalogue</h1>
<p align="center">Find a mod for your player, or use the field guide to make one of your own.</p>
<p align="center"><a href="https://1989.ro.to/mods/">Browse the catalogue</a> · <a href="https://1989.ro.to/guide/">Read the guide</a> · <a href="https://1989.ro.to/guide/1989-guide.txt">Download the offline edition</a></p>

Each mod page lists the supported player, what the mod changes and its individual `.roto` download. The collection includes 13 Granny mods and four reference packs for other hosts. Looking for the app itself? See [1989 for Android](https://github.com/bufferclick/1989).

## Run the site locally

From this repository’s root with Node.js 22:

```sh
npm ci --prefix web
npm test --prefix web
node web/build.mjs --release
node web/serve.mjs
```

The [site source](web/) builds the static pages at [1989.ro.to](https://1989.ro.to/). [Account and moderation services](ops/FIREBASE.md) are deployed separately from GitHub Pages.
