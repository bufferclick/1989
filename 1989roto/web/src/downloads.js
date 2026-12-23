// Published, immutable assets (never user-supplied links).
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const downloads = Object.freeze({
  player: releases + '1989-player-preview-v26.10/1989.apk',
  compiler: releases + 'roto-compiler-26.10/roto-mod-compiler.exe',
  guide: releases + 'roto-compiler-26.10/AI-Guide.txt',
  intro: releases + 'roto-compiler-26.10/Fast-Intro.roto',
});
// Build input for BOTH the static HTML and independently refreshed first-party feed.
export const catalogue = [
  {id:'buffer.speedrun',title:'Fast Intro mod',version:'2.0',category:'Gameplay',badge:'4×',filename:'Fast-Intro.roto',description:'Runs the Mobile 1.3.3 simulation clock at 4×, not just the bed camera. Day 1 to playable HUD: 19.60 s stock, 6.87 s modded in one Android 14 test. This is a game-wide setting, not an intro-only reset. Requires 1989 26.10+.',download:downloads.intro},
  {id:'buffer.legacy-granny',title:'Legacy: Granny',version:'1.0',category:'Visuals',badge:'Aa',filename:'Legacy-Granny.roto',description:'Adds “Legacy: Granny” below the main menu title in a Mobile 1.3.3 game copy signed with 1989.',download:'downloads/Legacy-Granny.roto'},
];
