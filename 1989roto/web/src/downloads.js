// Published, immutable assets (never user-supplied links).
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const playerEdition = '26.15';
export const compilerEdition = '26.15';
export const downloads = Object.freeze({
  player: releases + '1989-player-v26.15/1989.apk',
  compiler: releases + 'roto-compiler-26.15/roto-mod-compiler.exe',
  guide: releases + 'roto-compiler-26.15/AI-Guide.txt',
  intro: releases + 'roto-compiler-26.15/Fast-Intro.roto',
  stats: releases + 'roto-compiler-26.15/Performance-Stats.roto',
  credits: releases + 'roto-compiler-26.15/No-Start-Credits.roto',
  selector: releases + 'roto-compiler-26.15/Granny-Spawn-Selector.roto',
});
export const catalogue = [
  {id:'buffer.speedrun',slug:'fast-intro',title:'Fast Intro mod',github:'bufferclick',usesAI:true,version:'3.2',category:'Gameplay',badge:'20×',icon:'art/fast-intro.svg',filename:'Fast-Intro.roto',description:'Shortens the loaded intro, including Pause → Restart Run. Normal play and the original physics timestep return at the controls. This does not speed up loading or raise your FPS cap.\n\nChangelog — 3.2: adds a stable bundle ID for in-place updates. 3.1: budgets physics steps during the 20× intro. 3.0: accelerates the loaded intro and same-session restarts rather than the whole game.',download:downloads.intro},
  {id:'buffer.performance-stats',slug:'performance-stats',title:'Performance Stats',github:'bufferclick',usesAI:true,version:'1.2',category:'Utilities',badge:'FPS',icon:'art/performance-stats.svg',filename:'Performance-Stats.roto',description:'See FPS and milliseconds per delivered game frame in the bottom-left corner. These are frame times, not network ping.\n\nChangelog — player 26.15: the meter moves exactly 2 pixels right with no vertical change. It stays 10sp at 50% opacity. Pack v1.2 works with player 26.14 or later. If you already have it, update 1989, then sign and install the game again. No replacement pack is needed. Player 26.14 introduced the smaller, translucent display.',download:downloads.stats},
  {id:'buffer.no-start-credits',slug:'no-start-credits',title:'No Start Credits',github:'bufferclick',usesAI:true,showAIBadge:false,version:'1.0',category:'Utilities',badge:'Skip',icon:'art/no-start-credits.svg',filename:'No-Start-Credits.roto',description:'Skip the DVloper and OmGi presentations on cold launch. The Unity splash stays; this is not a speed change. Requires player 26.14 and a newly signed game.\n\nChangelog — 1.0: removes just the two game-credit entries from the startup playlist.',download:downloads.credits},
  {id:'buffer.granny-spawn-selector',slug:'granny-spawn-selector',title:'Granny Spawn Selector',github:'bufferclick',usesAI:true,version:'1.1',category:'Gameplay',badge:'1-4',icon:'art/granny-spawn-selector.svg',filename:'Granny-Spawn-Selector.roto',description:'Requires 1989 player 26.15 or later and Granny: Legacy Mobile 1.3.3. Download this separate mod, choose Add mod → Choose .roto files, then Sign Granny and confirm Android’s install or update. In the signed game, open Play → Options → Granny spawn. The four stops are 1 Basement, 2 Living room, 3 Bedroom, and 4 Middle floor (stair landing). Item Preset is a different slider.\n\nChangelog — 1.1: adds the 1-4 library icon. All four stops were played on Android 14. Turn the mod off and sign again to restore stock. The 26.14 player cannot apply this mod.',download:downloads.selector},
];
