// Advertise only editions with verified public assets. Data-only candidates can have a
// real detail page without being offered to an installed player that cannot run them.
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const playerEdition = '26.11';
export const downloads = Object.freeze({
  player: releases + '1989-player-preview-v26.11/1989.apk',
  compiler: releases + 'roto-compiler-26.11/roto-mod-compiler.exe',
  guide: releases + 'roto-compiler-26.11/AI-Guide.txt',
  intro: releases + 'roto-compiler-26.11/Fast-Intro.roto',
});
export const catalogue = [
  {
    id:'buffer.speedrun',slug:'fast-intro',title:'Fast Intro mod',github:'bufferclick',usesAI:true,
    version:'3.0',category:'Gameplay',badge:'20×',icon:'art/fast-intro.svg',filename:'Fast-Intro.roto',
    description:'Fast-forward the loaded intro, including Pause → Restart Run. Normal play resumes at the controls. Accelerates the game clock, not loading or your frame rate. Works with player 26.11.',download:downloads.intro,
  },
  {
    id:'buffer.performance-stats',slug:'performance-stats',title:'Performance Stats',github:'bufferclick',usesAI:true,
    version:'1.0',category:'Utilities',badge:'FPS',icon:'art/performance-stats.svg',filename:'Performance-Stats.roto',
    description:'In device testing. Shows displayed game FPS and milliseconds per frame, not network ping. This needs the 26.12 display adapter; the public 26.11 player cannot apply it.',download:null,
  },
];
