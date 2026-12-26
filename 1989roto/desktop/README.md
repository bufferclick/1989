# ROTO Project Compiler for Windows x64

The downloadable portable EXE contains Electron, its local renderer and the existing Python archive engine. It needs neither a network connection nor an installed Python. Renderer input never selects arbitrary filesystem paths: chooser, worker and paths live in the main process. New projects keep the library title independent from the game label, and read gameplay data directly from the authored folder on each build. Version 1 projects retain their explicit overrides without recreating the old form controls.

In a checkout, install Python and Pillow, use Node 24 and run `npm ci && npm start` here. On Windows, package `../tools/editor_engine.py` as `engine/roto-engine.exe` as shown in `1989-roto-projects.yml`, then `npm run package:win`. That workflow exercises the actual packaged window and compares its project output with the portable EXE.
