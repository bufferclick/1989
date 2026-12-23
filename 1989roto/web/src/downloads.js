// Published, immutable assets (never user-supplied links).
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const playerEdition = '26.11';
export const downloads = Object.freeze({
  player: releases + '1989-player-preview-v26.11/1989.apk',
  compiler: releases + 'roto-compiler-26.11/roto-mod-compiler.exe',
  guide: releases + 'roto-compiler-26.11/AI-Guide.txt',
  intro: releases + 'roto-compiler-26.11/Fast-Intro.roto',
});
// Build input for BOTH the static HTML and independently refreshed first-party feed.
export const catalogue = [
  {id:'buffer.speedrun',title:'Fast Intro mod',version:'3.0',category:'Gameplay',badge:'20×',filename:'Fast-Intro.roto',description:'After Mobile 1.3.3 loads, the intro runs with a 20× simulation clock until the controls appear. Works on a fresh start and Pause → Restart Run. Normal play stays at 1× unless you have a separate clock mod. Requires 1989 26.11 or later; remove the old Fast Intro pack before importing v3.',download:downloads.intro},
  {id:'buffer.legacy-granny',title:'Legacy: Granny',version:'1.0',category:'Visuals',badge:'Aa',filename:'Legacy-Granny.roto',description:'Adds “Legacy: Granny” below the main menu title in a Mobile 1.3.3 game copy signed with 1989.',download:'downloads/Legacy-Granny.roto'},
];
