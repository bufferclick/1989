"""Reduce work on the *dedicated bed-animation camera*, never on the player
camera, hiding cameras or stored Visuals options. The plain scene stays stock.
"""
import struct
from recipe import CAM,one,require

LAYER='UnityEngine.Rendering.PostProcessing.PostProcessLayer'
SIGHT=21.


def on_camera(level,path):
    go=one((g for g in level.names if level.path(g)==path),'Unique camera owner: '+path)
    comps=[level.sf.objects[p['component']['m_PathID']] for p in level.sf.objects[go].read_typetree()['m_Component']]
    cam=one((c for c in comps if c.type.name=='Camera'),'Camera component')
    layer=one((c for c in comps if c.type.name=='MonoBehaviour' and level.script(c)[1]==LAYER),'Post-processing layer')
    return cam,layer


def apply(level,scene):
    cam,layer=on_camera(level,CAM);v=cam.read_typetree();data=cam.get_raw_data()
    require(cam.path_id==17982 and v['far clip plane']==30. and v['m_TargetTexture']['m_PathID']==0 and cam.save_typetree(v)==data,'Different wake camera')
    # Keep its animation, full viewport, UI, FoV, clear colour and near plane.
    v['far clip plane']=SIGHT;scene.put(cam.path_id,cam,cam.save_typetree(v))
    # Read the engine's common MonoBehaviour header, not the implementation or
    # private data of a post effect. Move only this checked camera's enable bit.
    header=layer.parse_monobehaviour_head();src=layer.get_raw_data();script=header.m_Script
    require(src.startswith(struct.pack('<iqB3xiq',0,v['m_GameObject']['m_PathID'],header.m_Enabled,script.m_FileID,script.m_PathID)),'Unexpected camera effect header')
    if header.m_Enabled:
        require(header.m_Enabled==1,'Unexpected enable value');scene.put(layer.path_id,layer,src[:12]+b'\0'+src[13:])


def readback(level,enabled):
    camera,layer=on_camera(level,CAM);player,main_layer=on_camera(level,'PlayerStuff/Player/CameraShakeAnim/CameraPivot/Main Camera')
    require(camera.path_id==17982 and player.path_id==17992 and camera.read_typetree()['far clip plane']==(SIGHT if enabled else 30.) and player.read_typetree()['far clip plane']==45.,'Incorrect intro/player camera distance')
    if enabled:require(layer.parse_monobehaviour_head().m_Enabled==0,'Post-processing still attached to the fast bed view')
    return dict(bedFar=camera.read_typetree()['far clip plane'],bedPost=bool(layer.parse_monobehaviour_head().m_Enabled),playerFar=player.read_typetree()['far clip plane'],playerPost=bool(main_layer.parse_monobehaviour_head().m_Enabled))
