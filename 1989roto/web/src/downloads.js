// Published, immutable assets (never user-supplied links).
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const playerEdition = '26.14';
export const downloads = Object.freeze({
  player: releases + '1989-player-v26.14/1989.apk',
  compiler: releases + 'roto-compiler-26.14/roto-mod-compiler.exe',
  guide: releases + 'roto-compiler-26.14/AI-Guide.txt',
  intro: releases + 'roto-compiler-26.14/Fast-Intro.roto',
  stats: releases + 'roto-compiler-26.14/Performance-Stats.roto',
  credits: releases + 'roto-compiler-26.14/No-Start-Credits.roto',
});
export const catalogue = [
  {id:'buffer.speedrun',slug:'fast-intro',title:'Fast Intro mod',github:'bufferclick',usesAI:true,version:'3.2',category:'Gameplay',badge:'20×',icon:'art/fast-intro.svg',filename:'Fast-Intro.roto',description:'Shortens the loaded intro, including Pause → Restart Run. Normal play and the original physics timestep return at the controls. This does not speed up loading or raise your FPS cap.\n\nChangelog — 3.2: adds a stable bundle ID for in-place updates. 3.1: budgets physics steps during the 20× intro. 3.0: accelerates the loaded intro and same-session restarts rather than the whole game.',download:downloads.intro},
  {id:'buffer.performance-stats',slug:'performance-stats',title:'Performance Stats',github:'bufferclick',usesAI:true,version:'1.2',category:'Utilities',badge:'FPS',icon:'art/performance-stats.svg',filename:'Performance-Stats.roto',description:'Read displayed FPS and average milliseconds per delivered game frame. This measures game-image timestamps, not network latency or the configured FPS limit.\n\nChangelog — 1.2: the 26.14 player draws a smaller, 50%-opaque meter in the bottom left. Update the player and this mod, then sign and install the game again. Updating the library alone cannot change an installed game.',download:downloads.stats},
  {id:'buffer.no-start-credits',slug:'no-start-credits',title:'No Start Credits',github:'bufferclick',usesAI:true,showAIBadge:false,version:'1.0',category:'Utilities',badge:'Skip',icon:'art/no-start-credits.svg',filename:'No-Start-Credits.roto',description:'Skip the DVloper and OmGi presentations on cold launch. The Unity splash stays; this is not a speed change. Requires player 26.14 and a newly signed game.\n\nChangelog — 1.0: removes just the two game-credit entries from the startup playlist.',download:downloads.credits},
  {id:'buffer.granny-spawn-selector',slug:'granny-spawn-selector',title:'Granny Spawn Selector',github:'bufferclick',usesAI:true,version:'1.0',category:'Gameplay',badge:'Tested separately',icon:'art/granny-spawn-selector.svg',filename:'Granny-Spawn-Selector.roto',description:'Tested as a separate .roto on Android 14 with a compatible test player. The slider below Item Preset selects Basement, Living room, Bedroom or Middle floor (stair landing). All four stops reached playable runs; turning it off and re-signing restored the stock game assets. The released 26.14 player cannot apply this control.',download:null},
];
