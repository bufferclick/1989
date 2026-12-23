// Published, immutable assets (never user-supplied links).
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const playerEdition = '26.12';
export const downloads = Object.freeze({
  player: releases + '1989-player-preview-v26.12/1989.apk',
  compiler: releases + 'roto-compiler-26.12/roto-mod-compiler.exe',
  guide: releases + 'roto-compiler-26.12/AI-Guide.txt',
  intro: releases + 'roto-compiler-26.12/Fast-Intro.roto',
  stats: releases + 'roto-compiler-26.12/Performance-Stats.roto',
});
export const catalogue = [
  {id:'buffer.speedrun',slug:'fast-intro',title:'Fast Intro mod',github:'bufferclick',usesAI:true,version:'3.1',category:'Gameplay',badge:'20×',icon:'art/fast-intro.svg',filename:'Fast-Intro.roto',description:'Fast-forward the loaded intro, including Pause → Restart Run. The 26.12 player budgets physics updates during the 20× intro, then restores the original timestep and normal play at the controls. Does not raise your FPS cap. The emulator still showed very few frames; faster handoff is not the same as smooth rendering.',download:downloads.intro},
  {id:'buffer.performance-stats',slug:'performance-stats',title:'Performance Stats',github:'bufferclick',usesAI:true,version:'1.0',category:'Utilities',badge:'FPS',icon:'art/performance-stats.svg',filename:'Performance-Stats.roto',description:'See the game’s current displayed FPS and milliseconds per frame. Samples game-image timestamps over a short interval, not display refresh rate or network ping. Requires player 26.12 or later.',download:downloads.stats},
];
