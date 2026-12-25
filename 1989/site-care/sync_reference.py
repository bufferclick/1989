"""Refresh the handbook's offline source appendix using *explicit*, public project files.
The Pages repository can then build offline without a second checkout. Never harvest an
APK, home directory, private game asset, generated keystore, or environment variable.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
# Exact sources recorded in v26.17/provenance.json and mobile-settings/26.17/windows-project.json.
STABLE='905f019b4f7a7f52265342bece807e6bbc6510e8'
EDITOR='6122dba4ec0b40cdfed0025a2354e05ace01119b'
K='1989/mod-studio/app/src/main/java/app/buffer/n1989/studio/'
A='1989/android/app/src/main/java/app/buffer/n1989/'
J='1989/performance-lab/android/src/app/buffer/n1989/game/'
FILES=[
 ('compiler','Package writer','Start at make(); compare read_parts() with write_archive(). The former accepts a limited container vocabulary. It does not decide whether a particular game will consume a slot.', '1989roto/tools/compiler.py'),
 ('editor','Project and effect validation','Start at check_slots(), then follow build(). This is the desktop worker; an editor project is not a payload for Android.', '1989roto/tools/projects.py'),
 ('android-format','Android archive reader','Follow a manifest file row to the bytes that reach staging. A valid ZIP is only the first gate.', A+'PackageFormat.kt'),
 ('library','Import, enable and order','Compare adding a new family with replacing an existing version. Look for the preserved priority and enabled flag.', A+'Library.kt'),
 ('slots','Winning slots on Android','Read validate() for exact accepted keys and types, then stack() for first-winner precedence. The pack does not select a class, field offset or arbitrary file to modify.',K+'Slots.kt'),
 ('assembly','How the player builds a game','Follow the resolved stack through recipe selection and generation of the local game configuration. The authorized stock input stays separate; a mod pack contains no signed game.',K+'StudioPlan.kt'),
 ('title-author','Stock-style scene authoring','This is 1989 authoring code, not decompiled Granny C#. It works against a pinned arrangement of serialized objects rather than promising a generic scene editor.', '1989/title-build/tools/scene.py'),
 ('room-author','Rooms, slider and deferred activation','Find clone_slider(), the selection relay, and the Play activation. Distinguish the Options handle, actual room relays, and presentation; a label alone cannot move Granny.', '1989/spawn-lab/selector.py'),
 ('composition','Composing room, intro and world edits','A recipe that works alone can still address the wrong block after a title edit. Look for exact input and layout checks; an unknown base must stop the build.', '1989/spawn-build/player_recipe.py'),
 ('game-host','Game frame delivery','Read onSurfaceTextureUpdated() and the resets on lifecycle changes. This is Java that ships in the local game, not Java accepted from a .roto.',J+'StatsActivity.java'),
 ('menu-actions','The local menu action boundary','GameSession reads fixed keys from the signed build and only uses preferences in its own context. A labelled button is not arbitrary game code.',J+'GameSession.java'),
 ('control-layout','What resets when signing','Notice exactly which authored controls are reset on a new sign. Do not infer that the game data directory or the whole settings store is erased.',J+'ControlLayout.java'),
 ('preference-file','Portable global settings','The import is a bounded, versioned selection of preferences. It is not an account, a keystore or a complete Android backup.',J+'GlobalSettings.java'),
 ('update-record','Stable player discovery','A public game release is not necessarily a player release. Read the tag, package, version and asset checks before following an APK offer.',A+'ManagerReleases.kt'),
 ('unity-reader','Unity maintainer integration sample','This is an example for an editable Unity project with a declared consumer. It is not the Mobile 1.3.3 source, not its production subtitle recipe and not an audio loader.', '1989/host/unity/Assets/1989/RotoMenuSubtitle.cs'),
 ('audio-probes','Two distinguishable audio controls','These original rising/falling tones let a maintainer distinguish actual import and playback from one of the built-in themes. Generating the probes does not install a mod.', '1989/checks/chase-audio/make_probes.py'),
 ('render-profile','Mobile rendering profile in player 26.17','Read the named field changes, the byte readback, and the invariants for unrelated objects. Inputs to this function belong to the host, never the package.', '1989/world-settings/render_budget.py'),
 ('frame-metrics','Frame interval statistics','Compute average FPS over elapsed time instead of averaging reciprocals. A 100 ms stall belongs in the distribution.', '1989/optimization-lab/metrics.py'),
]

def at(ref, path):
    return subprocess.check_output(['git','show',ref+':'+path],cwd=ROOT)

def reference():
    listing=[]
    for key,title,intro,path in FILES:
        desktop=key in ('compiler','editor');ref=EDITOR if desktop else STABLE
        data=at(ref,path);listing.append(dict(key=key,title=title,intro=intro,path=path,revision=ref,edition='Tested Windows project worker (not a new public EXE)' if desktop else '26.17 stable source',sha256=hashlib.sha256(data).hexdigest(),code=data.decode('utf-8')))
    code=lambda p:json.loads(at(STABLE,p));r='1989/checks/results/mobile-1.3.3/'
    widgets=code(r+'title-map/contracts.json');input_contract=code(r+'player-input-contract/ingress.json');examples={}
    for folder in ('fast-intro','performance-stats','granny-spawn-selector','no-start-credits','granny-optimized','pocket-menu','double-saturation'):
        base='1989roto/mods-src/'+folder+'/';paths=subprocess.check_output(['git','ls-tree','-r','--name-only',STABLE,'--',base],cwd=ROOT,text=True).splitlines()
        examples[folder]={p[len(base):]:at(STABLE,p).decode().strip() for p in paths if p.endswith(('.json','.txt'))};assert 'roto.json' in examples[folder],folder
    return {'sources':listing,'examples':examples,'game':{'version':'1.3.3','stockSha256':widgets['stockSha256'],'engine':widgets['archive']['revision'],'sceneCounts':{k:v['counts'] for k,v in widgets['scenes'].items()},'widgets':widgets['widgetMap'],'namedChoices':input_contract['stockManagedLiterals']['chaseLabels'],'observedTitle':input_contract['titleBindings']['nodes']}}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    data=(json.dumps(reference(),ensure_ascii=False,indent=1)+'\n').encode();assert len(data)<400000
    target=ROOT/'1989roto/web/handbook/reference.json'
    if args.check:assert target.read_bytes()==data,'Refresh source appendix from its pinned commits'
    else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    print(f'{len(FILES)} pinned source files; {len(data):,} bytes with stock observations and examples')
