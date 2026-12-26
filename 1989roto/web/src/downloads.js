import collection from './collection.json' with {type:'json'};
// These rows have reviewed bytes on Pages, not invented GitHub release URLs.
// Keep the site-only transport out of feeds parsed by released players.
export const siteUpdates=collection.map(({id,bundleId,version,requiresPlayer,legacy,bytes,sha256,filename})=>({
  id,bundleId,version,requiresPlayer,legacy,bytes,sha256,file:`/packs/${sha256}/${filename}`
}));
// Published, immutable assets (never user-supplied links).
const releases = 'https://github.com/bufferclick/1989/releases/download/';
export const playerEdition = '26.18';
export const compilerEdition = '26.16';
export const packEdition = '26.15';
export const downloads = Object.freeze({
  player: releases + '1989-player-v26.18/1989.apk',
  compiler: releases + 'roto-compiler-26.16/roto-mod-compiler.exe',
  guide: '/guide/1989-guide.txt',
  intro: releases + 'roto-compiler-26.15/Fast-Intro.roto',
  stats: releases + 'roto-compiler-26.15/Performance-Stats.roto',
  credits: releases + 'roto-mods-26.18/No-Start-Credits.roto',
  legacyCredits: releases + 'roto-compiler-26.15/No-Start-Credits.roto',
  controls: releases + 'roto-mods-26.18/Better-Controls.roto',
  textures: releases + 'roto-mods-26.18/TEXTURES.roto',
  selector: releases + 'roto-compiler-26.15/Granny-Spawn-Selector.roto',
  optimized: releases + 'roto-mods-26.17/GrannyOptimized.roto',
});
export const catalogue = [
  {id:'buffer.speedrun',slug:'fast-intro',title:'Fast Intro mod',github:'bufferclick',usesAI:true,version:'3.2',category:'Gameplay',badge:'20×',icon:'art/fast-intro.svg',filename:'Fast-Intro.roto',description:'Shortens the loaded intro, including Pause → Restart Run. Normal play and the original physics timestep return at the controls. This does not speed up loading or raise your FPS cap.\n\nChangelog — 3.2: adds a stable bundle ID for in-place updates. 3.1: budgets physics steps during the 20× intro. 3.0: accelerates the loaded intro and same-session restarts rather than the whole game.',download:downloads.intro},
  {id:'buffer.performance-stats',slug:'performance-stats',title:'Performance Stats',github:'bufferclick',usesAI:true,version:'1.2',category:'Utilities',badge:'FPS',icon:'art/performance-stats.svg',filename:'Performance-Stats.roto',description:'See FPS and milliseconds per delivered game frame in the bottom-left corner. These are frame times, not network ping.\n\nChangelog — player 26.17: the meter moves 2 physical pixels up from 26.16 with no horizontal change. Player 26.15 moved it 2 pixels right; 26.16 kept that position. It stays 10sp at 50% opacity. Pack 1.2 works on 26.14+. Keep it, update 1989, then sign and install the game again.',download:downloads.stats},
  {id:'buffer.no-start-credits',slug:'no-start-credits',title:'No Start Credits',github:'bufferclick',usesAI:true,version:'1.1',category:'Utilities',badge:'Skip',icon:'art/no-start-credits.svg',filename:'No-Start-Credits.roto',description:'Requires 1989 player 26.18 or later. Keep your existing Credits 1.0 in the library: update 1989, tap the mod update count, then sign and install the game again.\n\nChangelog — 1.1: skips the two game credits and covers startup with a local loading screen until the title. It does not speed up the engine. Older players can still download 1.0 below.',download:downloads.credits},
  {id:'buffer.granny-spawn-selector',slug:'granny-spawn-selector',title:'Granny Spawn Selector',github:'bufferclick',usesAI:true,version:'1.1',category:'Gameplay',badge:'1-4',icon:'art/granny-spawn-selector.svg',filename:'Granny-Spawn-Selector.roto',description:'Requires 1989 player 26.15 or later and Granny: Legacy Mobile 1.3.3. Download this separate mod, choose Add mod → Choose .roto files, then Sign Granny and confirm Android’s install or update. In the signed game, open Play → Options → Granny spawn. The four stops are 1 Basement, 2 Living room, 3 Bedroom, and 4 Middle floor (stair landing). Item Preset is a different slider.\n\nChangelog — player 26.17: the lower rail now names just the selected room. All four stops were played on Android 14. Pack 1.1 keeps its 1-4 icon. Disable and sign again for stock Options.',download:downloads.selector},
  {id:'buffer.granny-optimized',slug:'granny-optimized',title:'GrannyOptimized',github:'bufferclick',usesAI:true,version:'1.0',category:'Utilities',badge:'GO',icon:'art/granny-optimized.svg',filename:'GrannyOptimized.roto',description:'Optional lower-detail graphics profile for Granny: Legacy Mobile 1.3.3. Requires 1989 player 26.17 or later. Import the separate .roto, enable it and sign the game. Turn it off and sign again to restore stock graphics.\n\nChangelog — 1.0: reduces texture and geometry work and requests unbuffered touchscreen delivery. At the stock 144 limit the tested software-rendered emulator delivered 2.13 FPS off and 2.25 on. This does not unlock FPS or establish lower heat or touch latency on a phone.',download:downloads.optimized},
  {id:'buffer.better-controls',slug:'better-controls',title:'Better Controls',github:'bufferclick',usesAI:true,version:'1.0',category:'Gameplay',badge:'HUD',icon:'art/better-controls.svg',filename:'Better-Controls.roto',description:'Requires 1989 player 26.18 or later. Move, resize and change the opacity of gameplay buttons. Import via Add mod → Choose .roto files; open Edit controls on the mod, save, then sign and install the game.\n\nChangelog — 1.0: edits the actual touch targets and supports layout transfer. The development player keeps the game’s own Pause → Controls Positioning action: save a position in game without re-signing. Size and opacity in stock Mobile are build presets, not live sliders.',download:downloads.controls},
  {id:'buffer.granny-textures',slug:'textures',title:'TEXTURES',github:'bufferclick',usesAI:true,version:'1.0',category:'Visuals',badge:'3D',icon:'art/textures.svg',filename:'TEXTURES.roto',description:'Requires 1989 player 26.18 or later. Select your own compatible rigged GLB for the living Granny visual. No model is bundled. Sign and install again after choosing a model or restoring the original.\n\nChangelog — 1.0: changes the visual while keeping the original rig, animation and physics. Public 26.18 cannot combine all these profiles. The development player supports TEXTURES with a subtitle, scoped intro, room selector and Better Controls in the same signed game.',download:downloads.textures},
  ...collection.map(({id,slug,title,version,category,badge,filename,description},i)=>({
    id,slug,title,version,category,badge,filename,description,github:'bufferclick',usesAI:true,
    icon:`art/${slug}.svg`,download:siteUpdates[i].file
  })),
];
