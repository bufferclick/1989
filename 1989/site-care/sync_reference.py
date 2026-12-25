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

# Keep the published player contract immutable. Separate the source a game owner
# can install from both a stock capability and the historical PC reconstruction.
PC='89533d0517b15c61712770a2aae6c1e2ad9d9e5c'
SKIN='78c28644002e5577c17e845215e5b968105a32dc'
WORK='aee7a0dde8f63c37bbfab86c2f0681c483550815'
PCROOT='original-port/unity/source/'
SKINROOT='1989/host/unity-samples/Textures/'
GROUPS=[
 ('pc-input','Touch, movement and view','Historical PC 1.0.3 recovery and Android diagnostic adapter. Mobile 1.3.3 uses a different game build. Start with the touch capture, then follow the movement and view consumers.',PC,PCROOT,['CrouchHolder.cs','LegacyGameplayTouch.cs','LegacyPlayerPad.cs','MobileFPS.cs','PlayerViewSettings.cs']),
 ('pc-interact','Doors, aim and interaction','Historical PC recovery. A .cs.inc is a fragment of its named class. It is not a component to drop into an unrelated Unity project.',PC,PCROOT,['AnimatedStuff.interaction.cs.inc','DoorRay.aim.cs.inc','InteractionPress.cs.inc','PickRay.aim.cs.inc','PickRay.items.cs.inc','PickRay.prompts.cs.inc']),
 ('pc-items','Inventory, item seeds and spawning','The remaining files under original-port/unity/source at the pinned revision. They illustrate concrete dependencies, not an exposed mobile inventory scripting API.',PC,PCROOT,['Inventory.cs','ItemSeedData.destroy.cs.inc','ItemSpawn.update.cs.inc']),
 ('skin-author','Create a compatible visual','Game owner: export only the rest rig, then build two original visual probes or supply your own geometry. The skin author uses stock Python. Do not put either program in a .roto.',SKIN,SKINROOT,['Editor/ExportSkinRig.cs','Authoring/mobile_rig.py','Authoring/build_skin.py']),
 ('skin-decode','Read a GLB and build the weighted mesh','Game owner: compare accessors, joint names and inverse bind matrices. Decode returns a Unity Mesh, not a Boolean. Geometry is built before assigning anything to the actor.',SKIN,SKINROOT,['Runtime/RiggedSkin.cs','Runtime/Buffer.Roto.Textures.asmdef']),
 ('skin-apply','Wire TEXTURES from the menu to the living actor','Game owner: these are the actual file picker, private persistence, renderer binding and restore path. Follow a cancelled pick and an incompatible skeleton through the same code as a successful choice.',SKIN,SKINROOT,['Android/SkinDocuments.java','Runtime/TexturesButton.cs','Runtime/GrannyTextures.cs','Runtime/GrannySkinTarget.cs']),
 ('skin-test','Animate the replacement and check the collider','Engine test on an original two-bone actor. It measures the result of BakeMesh after sampling an AnimationClip, and checks the capsule independently. A pass is not an on-device result in Granny.',SKIN,SKINROOT,['Tests/make_skin.py','Tests/VisualContract.cs','Tests/Buffer.Roto.Textures.Tests.asmdef']),
 ('lab-worker','Worker for the three development projects','Save this validator as worker/projects.py. Its sibling compiler.py is the unchanged package writer in the stable source reader. This Python source does not update the released Windows EXE.',WORK,'1989roto/tools/',['projects.py']),
 ('mobile-visual','How the title and living mesh are bound','Sign-time author, not a runtime Unity plug-in. The source verifies both asset banks; it never replaces the shared original mesh. This file depends on the checked-out scene writers, not just the standard library.',WORK,'1989/skin-studio/',['skin_recipe.py']),
 ('mobile-picker','What happens to the chosen GLB','Trace the Android Files read, joint remap, atomic selection and insertion of bounded streams into the signing plan. Installation, not returning from Files, changes the game.',WORK,K,['TexturesActivity.kt','SkinProfile.kt','SkinMesh.kt']),
 ('mobile-witness','How to tell a moving skin from a successful import','Disposable check only. Compare the installed asset bytes and the visible actor on its original layer; the blank geometry is a negative control. Do not include the test camera in a normal player.',WORK,'1989/skin-studio/',['observe.py','check_game.py']),
 ('portable-host','Portable control drafts and the loading screen','Working host, separate from the released game or any pack payload. The settings file carries a named six-row profile; the loading screen controls presentation, not the Unity engine clock.',WORK,J,['ControlProfile.java','StartupScreen.java']),
 ('hud-author','Bind the six gameplay control families','Working player source, not the public 26.17 contract. The pack selects a built-in layout editor; the first-party host owns geometry, alpha and navigation. No author-supplied callback names.',WORK,'1989/control-studio/',['hud_recipe.py']),
 ('hud-edit','Build and persist a control profile','Working player source. Follow selection, drag, scale, opacity and Apply to all, then the little-endian writes to the already-verified scene. Profiles are managed separately from Unity PlayerPrefs.',WORK,K,['BetterLayout.kt','ControlsActivity.kt','ControlsPreview.kt']),
 ('heat-source','Read battery temperature and thermal status','Working player source, not an additional sensor or a cooling mod. Observe the lifecycle, unknown readings and update frequency.',WORK,J,['DeviceHeat.java']),
]

def collections():
    out=[]
    for key,title,description,rev,base,names in GROUPS:
        ls=[]
        for n in names:
            data=at(rev,base+n);ls.append(dict(name=n,path=base+n,sha256=hashlib.sha256(data).hexdigest(),code=data.decode()))
        out.append(dict(key=key,title=title,description=description,revision=rev,files=ls))
    tracked=lambda r,b:set(subprocess.check_output(['git','ls-tree','-r','--name-only',r,'--',b],cwd=ROOT,text=True).splitlines())
    assert {s['path'] for g in out if g['key'].startswith('pc-') for s in g['files']}==tracked(PC,PCROOT)
    assert {s['path'] for g in out if g['key'].startswith('skin-') for s in g['files']}==tracked(SKIN,SKINROOT)-{SKINROOT+'README.md'}
    return out

def development_projects():
    # Copy only these text inputs. Preserve their final LF: the payload bytes
    # participate in the deterministic pack. No game assets or GLBs in the book.
    assert at(EDITOR,'1989roto/tools/compiler.py')==at(WORK,'1989roto/tools/compiler.py')
    rows=[]
    for name,slug,effect in [('TEXTURES','textures','actors/granny-visual'),('Better-Controls','better-controls','controls/editor'),('No-Start-Credits','no-start-credits','start/credits')]:
        prefix=f'mods-src/{slug}/';files={p:at(WORK,'1989roto/'+p).decode() for p in [name+'.1989project',prefix+'roto.json',prefix+'overlay/'+effect+'.json']}
        data=at(WORK,'1989/mods/'+name+'.roto');rows.append(dict(name=name,files=files,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    return dict(source=WORK,packs=rows)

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
    return {'sources':listing,'development':development_projects(),'collections':collections(),'skinBinding':json.loads((ROOT/'1989/checks/results/mobile-1.3.3/granny-skin/bindings.json').read_bytes()),'examples':examples,'game':{'version':'1.3.3','stockSha256':widgets['stockSha256'],'engine':widgets['archive']['revision'],'sceneCounts':{k:v['counts'] for k,v in widgets['scenes'].items()},'widgets':widgets['widgetMap'],'namedChoices':input_contract['stockManagedLiterals']['chaseLabels'],'observedTitle':input_contract['titleBindings']['nodes']}}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    data=(json.dumps(reference(),ensure_ascii=False,indent=1)+'\n').encode();assert len(data)<400000
    target=ROOT/'1989roto/web/handbook/reference.json'
    if args.check:assert target.read_bytes()==data,'Refresh source appendix from its pinned commits'
    else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    print(f'{len(FILES)+sum(len(g[-1]) for g in GROUPS)} pinned source files; {len(data):,} bytes with stock observations and examples')
