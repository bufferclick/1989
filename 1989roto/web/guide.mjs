// Static, readable without JS. Each chapter can be opened, copied, bookmarked or reloaded.
export const GH='https://github.com/bufferclick/1989', SITE_REPO='https://github.com/bufferclick/1989roto';
const code=t=>'<pre><code>'+t.replaceAll('&','&amp;').replaceAll('<','&lt;')+'</code></pre>';
export const termux=`pkg update
pkg install python gh openjdk-17 coreutils
# Authenticate to github.com in YOUR terminal. Use the browser/device flow.
gh auth login --hostname github.com --web`;
export const setup=`(
set -eu
umask 077
tools="$HOME/1989-player-tools/1989/mod-studio/publish"
backup="$HOME/1989-private-backup"
mkdir -p "$tools" "$backup"; chmod 700 "$backup"
helper="$tools/setup-player-key.py"
gh api 'repos/bufferclick/1989/contents/1989/mod-studio/publish/setup-player-key.py?ref=21e03c302fc161d76ec29999a89377b58624ecbe' --jq '.content' > "$tools/helper.b64"
base64 -d "$tools/helper.b64" > "$helper"
printf '%s  %s\\n' afa302e088e9f7620d26ae921610db82264ad00c5d01c54eeaa88fa31e690af0 "$helper" | sha256sum -c -
python3 "$helper" "$backup/player.p12"
)`;
export const humanChapters = ['authoring','format','install','testing','publishing'];
export const topics={
 install:['Install and update a signed game',`<p>Install Granny: Legacy Mobile 1.3.3 separately. 1989 is a player for mods, not a copy of the game. Use your own installation or point 1989 at the matching original APK.</p>
<ol><li>Download a <b>.roto</b> from its mod page. In 1989 tap <b>Add mod → Choose .roto files</b>. Browse Community Mods opens this site; there are no preinstalled choices.</li>
<li>When the catalogue offers newer releases, tap <b>X mods can be updated</b> to replace them in their exact slots; on/off settings stay put. Then sign again.</li>
<li>On Home, tap a library row to enable, disable, remove or move it. The first enabled mod wins <em>per setting</em>. Two mods can contribute different settings. Tap Mod details to see what won.</li>
<li>Open <b>Advanced settings → Edit</b> to inspect or change the effective game icon and name. The catalogue icon is separate: it identifies the mod on this website.</li>
<li>Tap <b>Sign Granny</b>. If Android asks, allow this app to install, then approve <b>Install</b> or <b>Update</b>. The player opens the signed game. If you cancel, tap Install game to retry. Do not uninstall your game or hunt for a game APK in Files.</li></ol>
<h2>Update the player, then the game</h2><p>Open the existing 1989 app. Accept its verified player update and Android’s Update prompt; keep the installation and its key. The light-blue UPDATE AVAILABLE label in a library row is informational. Use the update button above the rows, then sign and install the game again. A checked library is not an updated game.</p><h2>Keep your FOV and saves</h2><p>Use the same player installation to update the same signed game. Android preserves its data directory on an in-place update; a different signing key cannot take ownership of it. <b>Global settings</b> is on by default before signing in 26.13. It updates one game sandbox, so changes made while playing (visuals, gold, local purchases and achievements) stay in that game. Only control positions reset at the next sign. Turn it off for a fresh, isolated game; turning it back on returns to your shared game. In 26.14, More options → Global settings file can export or import the supported offline preferences as readable <code>global.settings</code>. This is not a full backup or cloud sync. Do not clear app data. A separate preview, the original game and an explicitly separate copy do not share private saves. Keep the older installation if you need those settings. In the <a href="https://github.com/bufferclick/1989/tree/1989-player-v26.12/1989/checks/results/mod-studio/v26.12">Android 14 before/after captures</a>, the signed game still displayed Field of view 85f and FPS Limit 60 after Update.</p>`],
 authoring:['Make your first mod by hand',`<p><b>Goal:</b> make a gravity mod, compile it, sign a game with it, and test the result. No AI, account or programming language is required. You need an ordinary text editor, the Windows x64 ROTO Compiler, the Android player, and the supported game. You do not need the game APK in your project folder.</p>
<h2>1. Decide what should change</h2><p>A mod asks the player to apply a known recipe. For this example, halve vertical gravity for physics bodies. That does not imply the scripted player can fly. Read the <a href="/guide/format/">slot reference</a> before designing a feature. An invented path or DLL cannot add a capability.</p>
<h2>2. Make a clean folder</h2><p>Turn on file extensions in Explorer. Save files as plain UTF-8, not rich text and not <code>gravity.json.txt</code>. Paths and names are case-sensitive.</p>
${code('Soft-Fall/\n  roto.json\n  overlay/\n    world/\n      gravity.json')}<h2>3. Write the identity</h2><p>Put the following in <code>Soft-Fall/roto.json</code>. Replace the example mod ID and creator with your own. Keep the ID for future releases; increment the version instead. Your mod title is not the signed game’s Android name.</p>
${code('{\n  "id": "example.soft-fall",\n  "title": "Soft Fall",\n  "creator": "your-github-login",\n  "version": "1.0",\n  "target": "granny-legacy-android"\n}')}<h2>4. Add one effect</h2><p>Put the next line in <code>overlay/world/gravity.json</code>. Use a number, not the string <code>"0.5"</code>. Omit all unused settings; do not add blank files.</p>
${code('{"multiplier":0.5}')}<h2>5. Build the actual file</h2>
<ol><li><a href="/downloads/compiler/">Open the Windows Electron compiler</a>. Choose <b>Soft-Fall</b>, not its overlay subfolder. Verify the mod ID, creator, title and version.</li>
<li>Leave game name and icon empty for this physics-only mod. This lets an unrelated branding mod win its own slots. A mod’s square website icon is supplied separately at submission.</li>
<li><b>Save project</b> outside the source, e.g. beside Soft-Fall as <code>Soft-Fall.1989project</code>. This is editable project metadata, not the downloadable mod.</li>
<li><b>Build .roto</b> outside the source, e.g. <code>Soft-Fall-1.0.roto</code>. Use a new filename rather than overwriting a previous release. Share the .roto, not a ZIP containing the project folder.</li></ol>
<h2>On a phone or Linux instead</h2><p>In Termux install Python, Git and GitHub CLI if needed. Use the <a href="https://github.com/bufferclick/1989/blob/2ff14a7/1989roto/tools/compiler.py">standard-library Python packer</a> (Python 3.9+). From the root of the primary repository checkout:</p>
${code('python3 1989roto/tools/compiler.py --init-id "$HOME/Soft-Fall"\npython3 1989roto/tools/compiler.py "$HOME/Soft-Fall" "$HOME/Soft-Fall-1.0.roto"\npython3 -m zipfile -l "$HOME/Soft-Fall-1.0.roto"')}<p>The packer writes sizes and hashes; do not hand-edit a compiled archive. It does not prove your slot works in the game. Next: <a href="/guide/testing/">verify on the phone</a>.</p>`],
 format:['Supported slots and package format',`<p>Each source path below is exact. Each text/JSON payload fits 1,024 UTF-8 bytes. Don’t add code, game assets, arbitrary callbacks or APKs. Use one path or combine compatible ones.</p>
<dl><dt>overlay/player/intro.json</dt><dd><code>{"scale":20}</code> — the loaded intro and restart only. Restores the base clock at controls. Requires 26.11+; 26.12 also budgets fixed physics steps.</dd>
<dt>overlay/hud/performance.json</dt><dd><code>{"enabled":true}</code> — FPS and frame time of images delivered by the game, not ping or touch delay. Requires 26.12+. Starting with 26.14 the bottom-left meter is 10sp with 50% opacity. In 26.15 it moves two physical pixels right. Update the player and mod, then sign and install the game again. No script, destination or class name may be supplied.</dd>
<dt>overlay/options/granny-spawn.json</dt><dd>Player 26.15+: <code>{"rooms":["basement","living-room","bedroom","middle-floor"]}</code>. Adds a separate four-stop Options slider, not an Item Preset or arbitrary coordinate.</dd>
<dt>overlay/library/icon.png</dt><dd>Player 26.15+: optional 256 × 256 still PNG for this library row. Not the signed game icon. The byline uses the creator field.</dd>
<dt>overlay/start/credits.json</dt><dd><code>{"skip":true}</code> — player 26.14+. Omit the DVloper and OmGi startup presentations; keep the Unity splash. No timing or scene name may be supplied.</dd>
<dt>overlay/visuals/saturation.json</dt><dd><code>{"multiplier":2}</code> doubles saturation of the rendered game. Range 0 (greyscale) to 3; 1 is neutral. Player 26.13+.</dd>
<dt>overlay/ui/menu.json</dt><dd>Player 26.13+: a draggable handle and 1–6 author-labelled buttons. A tap invokes a checked game action. Compose <code>addGold</code> (integer 1–1000), <code>setSaturation</code> (0–3) and <code>toggleStats</code> (no value).</dd>
<dt>overlay/game/clock.json</dt><dd><code>{"scale":2}</code> — initial game clock, one of 0.5, 1, 2, 4. Not a frame-rate cap.</dd>
<dt>overlay/world/gravity.json</dt><dd><code>{"multiplier":0.5}</code> — 0.5, 1, 1.5 or 2 times stock gravity.</dd>
<dt>overlay/menu/subtitle.txt</dt><dd>One trimmed line, 1–32 printable ASCII characters, no angle brackets. The old example is no longer listed; the slot still works.</dd>
<dt>overlay/player/wake.json</dt><dd><code>{"speed":10}</code>, integer 10 only. Legacy bed-camera effect; does not shorten the whole wait.</dd>
<dt>overlay/app/icon.png</dt><dd>Optional square, still 256 × 256 PNG up to 320 KiB. Launcher artwork, not your mod’s catalogue icon or avatar.</dd>
<dt>overlay/app/export.json</dt><dd>All three keys required. Keep the default game ID for normal play. A new Android identity has separate data.</dd></dl>${code('{"apkName":"SoftFall.apk","appName":"Soft Fall","bundleId":"app.buffer.n1989.grannylegacy.modded"}')}<h2>What the compiler writes</h2><p>A schema-1 ZIP with <code>manifest.json</code> at its root, and exactly the listed payloads. No enclosing folder, directory members, links or duplicates. The manifest contains schema, id, title, creator, version, target and files. Each file record lists path, uncompressed byte count and lowercase SHA-256. <code>roto.json</code> is not inside. A mod ID has 2–7 lowercase alphanumeric segments starting with a letter, separated by a dot or hyphen; no more than 64 characters. Versions have two or three numeric components of 1–4 digits.</p><p>The compiler also writes the generated mod bundle ID as a ZIP comment: <code>1989.bundle/1:</code> followed by a lowercase UUID v4. Keep the saved project or the initialized source for updates; start a new project for a different mod. This ID is not the APK package hint.</p><h2>A working menu recipe</h2>${code('{"title":"Mods","buttons":[{"label":"+1000 gold","action":"addGold","value":1000},{"label":"Colour ×2","action":"setSaturation","value":2},{"label":"Frame meter","action":"toggleStats"}]}')}<p>Put this object in <code>overlay/ui/menu.json</code>. Compare the balance in the actual local Shop before and after using the first button. A screenshot of the mod button is not proof of a changed balance. For effects needing another game API, add and test a host capability against the pinned game before distributing a recipe.</p>`],
 testing:['Test, troubleshoot and release',`<h2>Make a comparison you can repeat</h2>
<ol><li>Back up what the game itself lets you back up. Do not clear data or uninstall an existing app. Record the game version, player edition, enabled stack, order and starting location.</li>
<li>Sign once with the mod off. Record the exact baseline event. For gravity, drop the same physics-driven object from the same location. Don’t use the speed of a menu animation as evidence.</li>
<li>Enable just your mod, sign again and approve <b>Update</b> for the same game. Repeat the action. Test both an ordinary start and a restart if the feature depends on a lifecycle event.</li>
<li>Turn it off and sign once more. Check that the baseline returns, that controls remain usable, and that settings like FOV stay where you set them. Never replace the stock installation.</li>
<li>Try a non-conflicting second mod; then deliberately reorder a mod that uses the same slot. Use Mod details to distinguish “skipped” from a runtime problem.</li></ol>
<h2>If it fails</h2>
<dl><dt>“Cannot apply”</dt><dd>Check exact slot name, payload type and required edition. Test on the matching Mobile 1.3.3 APK. Renaming a ZIP to .roto is not a build.</dd>
<dt>Import says the ID already exists</dt><dd>Keep your source. Use the reviewed catalogue update on Home to keep the existing slot, then sign again. A different mod needs its own generated ID. Removing a library entry does not uninstall the game.</dd>
<dt>Settings look reset</dt><dd>Check which game copy you opened. The original, a separate preview’s game and a package with a different ID have separate Android data. Continue with the original signer and same copy. Do not uninstall to resolve a conflict.</dd>
<dt>“It shows 20 FPS / 50 ms”</dt><dd>That is about 50 milliseconds between displayed game frames. 60 FPS is about 16.7 ms. It is not server latency. A high simulation clock is not a promise of high FPS.</dd></dl><p>Publish both the tested .roto and its source if you own it. State which game/player were tested, what actually changed, how to undo it, and what you did not measure.</p>`],
 publishing:['Submit a mod and credit its author',`<ol><li>Prepare your compiled .roto, a public download link starting with <code>https://karnlinks.pages.dev/</code>, and an HTTPS URL for a small square mod icon you own. Don’t use an entire screenshot as the icon.</li>
<li>Open <a href="/submit/">Submit a mod</a> and sign in with GitHub. Your username and profile picture are tied to that account. The mod icon is separate from the creator’s PFP.</li>
<li>Write a clear name and describe the tested effect and minimum player version. Choose the category. Answer <b>Does this mod use generative AI in any way?</b> Yes adds the public “Made with Generative Ai” label. No adds no label.</li>
<li>Submit for review. Open <a href="/account/submissions/">My submissions</a> to see the status. Pending edits don’t replace the approved listing. Once accepted, open the card and copy its page URL, not the temporary download destination.</li></ol>`],
 'mobile-signing':['Set up the player update key from mobile',`<p><b>For the owner of the 1989 player only.</b> Mod creators and players do not need this setup. The permanent player key signs manager updates; it is not the game key Android generates inside each 1989 installation, and it is not the website credential. The public stable 26.12 is already signed. Do not generate another key; the commands below are for initial provisioning or restoring the original backup only.</p>
<h2>Preferred: Termux</h2><p>Use a maintained Termux installation. Work inside its private home, not Downloads or shared storage. These commands open the normal GitHub device login: enter its code only on GitHub.</p>
${code(termux)}<p>Already created a player.p12 on another device? Do not create a second key. Restore the original encrypted backup privately, and run the Python command with <code>--existing</code> before the path, only if the secret is missing. For a first-time setup:</p>
${code(setup)}<p>Enter the backup password at the hidden prompt. The helper refuses to overwrite a key or replace an existing Actions secret. Keep a second encrypted backup outside Termux and keep the password separately. Uninstalling Termux deletes its private home.</p>
<h2>Google Cloud Shell</h2><p>Technically yes: the same Linux helper runs in an interactive personal Cloud Shell with Python 3, GitHub CLI and JDK 17 (<code>command -v python3 gh keytool</code>). Install missing tools first and sign in to GitHub, not just Google. Prefer Termux for a production key: Cloud Shell’s home is persistent cloud storage, and the VM is temporary. Never use a shared project shell, paste a keystore into a terminal command, or rely on the shell as your only backup.</p><p>“Configured” means the repository accepted <code>ANDROID_PLAYER_SIGNING</code>. A later tested, owner-signed stable APK is still needed; this cannot turn an older preview into an in-place update. Never send the password, secret or .p12 in chat.</p>`],
 ai:['AI mod author guide',`<p>Start with the current guide, not a copied 26.10 prompt. Give the assistant both public repositories: <a href="${GH}">${GH}</a> (the player, recipes and tests) and <a href="${SITE_REPO}">${SITE_REPO}</a> (the public site). Here is a prompt to copy along with the guide:</p>
${code(`I want to make this mod: [effect]. I have player edition [version] on Android. Read ${GH} for the implemented slots and device tests, and ${SITE_REPO} for the public catalogue and author guides. Check my installed release, not just the development branch. First tell me if the effect is supported. If it is, build the source folder and .roto, show how to install it, and give an off/on/off in-game test. Say which checks actually ran. If it isn't supported, name the missing game-side capability; don't invent a slot or give me a fake download.`)}`],
};

// Render the same vetted chapters as a readable offline file; there is no second
// set of hand-maintained slot names. Only the authored HTML above is accepted here.
export function offlineManual(edition) {
  const plain = html => html
    .replace(/<a href="([^"]+)">([^<]+)<\/a>/g, (_, url, label) => `${label} (${new URL(url,'https://1989.ro.to/').href})`)
    .replace(/<h2>([\s\S]*?)<\/h2>/g, '\n\n$1\n')
    .replace(/<li>/g, '\n• ').replace(/<\/(?:p|ol|ul|li|dl|dd|dt|pre)>/g, '\n')
    .replace(/<[^>]+>/g, '').replaceAll('&lt;', '<').replaceAll('&gt;', '>').replaceAll('&amp;', '&')
    .replace(/\n{3,}/g, '\n\n').trim();
  const sections=humanChapters.map(key => {
    const [title, html]=topics[key]; return `${title}\n${'='.repeat(title.length)}\n\n${plain(html)}`;
  });
  return `1989 · Make a mod without AI\nPublic player: ${edition}. ${edition==='26.11'?'Features marked 26.12 are still in device testing.':''}\n\n${sections.join('\n\n\n')}\n`;
}
