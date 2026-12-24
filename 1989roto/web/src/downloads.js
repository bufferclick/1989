// Published, immutable assets (never user-supplied links).
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const playerEdition = '26.13';
export const downloads = Object.freeze({
  player: releases + '1989-player-v26.13/1989.apk',
  compiler: releases + 'roto-compiler-26.13/roto-mod-compiler.exe',
  guide: releases + 'roto-compiler-26.13/AI-Guide.txt',
  intro: releases + 'roto-compiler-26.13/Fast-Intro.roto',
  stats: releases + 'roto-compiler-26.13/Performance-Stats.roto',
  menu: releases + 'roto-compiler-26.13/Pocket-Menu.roto',
  saturation: releases + 'roto-compiler-26.13/Double-Saturation.roto',
});
export const catalogue = [
  {id:'buffer.speedrun',slug:'fast-intro',title:'Fast Intro mod',github:'bufferclick',usesAI:true,version:'3.2',category:'Gameplay',badge:'20×',icon:'art/fast-intro.svg',filename:'Fast-Intro.roto',description:'Shortens the loaded intro, including Pause → Restart Run. Normal play and the original physics timestep return at the controls. This does not speed up loading or raise your FPS cap.\n\nChangelog — 3.2: adds a stable bundle ID for in-place updates. 3.1: budgets physics steps during the 20× intro. 3.0: accelerates the loaded intro and same-session restarts rather than the whole game.',download:downloads.intro},
  {id:'buffer.performance-stats',slug:'performance-stats',title:'Performance Stats',github:'bufferclick',usesAI:true,version:'1.1',category:'Utilities',badge:'FPS',icon:'art/performance-stats.svg',filename:'Performance-Stats.roto',description:'Read displayed FPS and average milliseconds per delivered game frame. This measures game-image timestamps, not network latency or the configured FPS limit.\n\nChangelog — 1.1: on player 26.13 the meter moves to the bottom left, shows whole FPS and retains decimal milliseconds. Adds a stable update ID. 1.0: introduced the frame meter on player 26.12.',download:downloads.stats},
  {id:'buffer.pocket-menu',slug:'pocket-menu',title:'Pocket Menu',github:'bufferclick',usesAI:true,version:'1.0',category:'Gameplay',badge:'+1000',icon:'art/pocket-menu.svg',filename:'Pocket-Menu.roto',description:'Drag Mods to a convenient spot, tap it, then use +1000 gold in the locally signed game. Check your balance in Granny’s Shop. The handle position is not saved. Requires player 26.13.\n\nChangelog — 1.0: first release of the movable offline reward menu.',download:downloads.menu},
  {id:'buffer.double-saturation',slug:'double-saturation',title:'Double Saturation',github:'bufferclick',usesAI:true,version:'1.0',category:'Visuals',badge:'2×',icon:'art/double-saturation.svg',filename:'Double-Saturation.roto',description:'Double the colour saturation of the game image without changing the launcher icon, Android controls or FPS limit. Channels already at their limit can clip. Requires player 26.13.\n\nChangelog — 1.0: first release of the 2× game-image filter.',download:downloads.saturation},
];
