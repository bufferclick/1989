"""Translate the two Unity drawables, not the Joystick's input coordinate system.
The real dragCircle still supplies the thumb's motion and MobileFPS still reads
that Joystick. No new sprite, second joystick, Android overlay or animation clock.
"""
import copy
from markers import empty
from selector import one, ref, require, xy


def install(bank, level, receiver, signals):
    sf = bank.sf
    ring = bank.named('UI_Elements/Mobile_Port/JoystickParent/JoystickRing')
    circle = bank.named('UI_Elements/Mobile_Port/JoystickParent/JoystickRing/Joystick')
    slider = sf.objects[27883]
    require(level.script(slider)[1] == 'UnityEngine.UI.Slider', 'Missing uGUI slider')
    node = level.node(slider)
    targets = {}
    # Each slider drives one axis of an invisible handle. Its other axis is full
    # stretch and the driven axis keeps the original face's local size. Three
    # signed digits cover wide screens to within 1/128 of the disk diameter.
    for rect in (ring, circle):
        row = rect.read_typetree(); go = row['m_GameObject']['m_PathID']
        parts = bank.existing(go)['m_Component']
        comps = [sf.objects[p['component']['m_PathID']] for p in parts]
        image = one((o for o in comps if o.type.name=='MonoBehaviour' and level.script(o)[1]=='UnityEngine.UI.Image'), 'Joystick image')
        renderer = one((o for o in comps if o.type.name=='CanvasRenderer'), 'Joystick canvas renderer')
        size = row['m_SizeDelta']; require(size==xy(105.,105.), 'Unexpected joystick face dimensions')
        cur = rect.path_id; layer = sf.objects[go].read().m_Layer
        for axis in ('x','y'):
            for digit, pitch in enumerate((4., 1/4, 1/64)):
                # At value zero the handle is exactly centred in its parent.
                lo,hi = xy(0,0),xy(1,1);lo[axis],hi[axis]=.5-8*pitch,.5+8*pitch
                _,track = bank.trans('1989 face track',cur,rect=True,layer=layer,m_AnchorMin=lo,m_AnchorMax=hi,m_Pivot=xy(.5,.5))
                lo,hi = xy(0,0),xy(1,1); lo[axis]=hi[axis]=.5; delta=xy(0,0); delta[axis]=size[axis]
                face,cur = bank.trans('1989 face offset',track,rect=True,layer=layer,m_AnchorMin=lo,m_AnchorMax=hi,m_Pivot=xy(.5,.5),m_SizeDelta=delta)
                # Slider must NOT be on the dragCircle or in its event hierarchy:
                # a Selectable there would become the nearest drag handler.
                control,_ = bank.trans('1989 face drive',signals,rect=True)
                v=empty(node);v.update(m_GameObject=ref(control),m_Script=level.typed(slider)['m_Script'],m_Enabled=1,m_Interactable=False,m_HandleRect=ref(cur),m_Direction=0 if axis=='x' else 2,m_MinValue=-8.,m_MaxValue=8.,m_WholeNumbers=True,m_Value=0.)
                idx=bank.insert(slider,v);bank.component(control,idx);targets.setdefault((axis,digit),[]).append(idx)
        # Keep the visible Image and CanvasRenderer IDs, sprite, material, tint
        # and sorting order. Leave a colourless raycast surface where the real
        # event handler has always been. No moving graphic accepts raycasts.
        for obj in (image,renderer):
            value=bank.existing(obj.path_id); hit=copy.deepcopy(value); value['m_GameObject']=ref(face)
            if obj is image:
                require(hit['m_RaycastTarget'], 'Missing joystick hit target');hit['m_Color']['a']=0.;value['m_RaycastTarget']=False
            slot=parts.index({'component':ref(obj.path_id)});parts[slot]={'component':ref(bank.insert(obj,hit))};bank.component(face,obj.path_id)
        # Draw the ring BEFORE its thumb, as the original parent Graphic did.
        children=bank.existing(rect.path_id)['m_Children'];children.insert(0,children.pop())
    for (axis,digit),ids in targets.items():
        for value in range(-8,9):
            receiver('1989 float '+axis+str(digit)+':'+str(value), ids, value)
