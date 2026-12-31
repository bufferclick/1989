"""Full-screen Unity RectTransforms, in CanvasScaler reference units (match height).
Keep separate entries for mutually exclusive button faces; an inactive Drop/Use
must not steal an otherwise empty look area. Geometry only, not game pixels.
"""
KEYS=('Joystick','Settings','Crouch','Main','Drop','Use')
FACES=('JoystickRing','SettingsAction','ButtonActionCrouch','DoorActionButton','DropText','RemoteUse/TextAction')

def surfaces(level):
    sf=level.sf; pick=level.typed(sf.objects[26978]);rows=[];faces=[]
    for index,key in enumerate(KEYS):
        pp=pick[key.lower()+'UsageUI'];roots=set()
        for ptr in pp if isinstance(pp,list) else [pp]:
            o=sf.objects[ptr['m_PathID']];roots.add(o.path_id if o.type.name=='GameObject' else o.read().m_GameObject.m_PathID)
        roots={r for r in roots if not any(level.path(r).startswith(level.path(other)+'/') for other in roots-{r})}
        primary=[]
        for root in sorted(roots):
            rect=level.tr[root].read_typetree();anchor=rect['m_AnchorMin'];assert anchor==rect['m_AnchorMax'] and rect['m_Pivot']=={'x':.5,'y':.5}
            base=[index,anchor['x'],1-anchor['y'],rect['m_AnchoredPosition']['x'],-rect['m_AnchoredPosition']['y']]
            def visit(g,t,w,h,sx,sy,x,y):
                for comp in sf.objects[g].read_typetree()['m_Component']:
                    c=sf.objects[comp['component']['m_PathID']]
                    if c.type.name!='MonoBehaviour' or level.script(c)[1] not in ('UnityEngine.UI.Image','TMPro.TextMeshProUGUI'):continue
                    values=level.typed(c);row=[g,*base,x,-y,abs(w*sx),abs(h*sy)]
                    if values['m_RaycastTarget']:rows.append(row)
                    if level.path(g).endswith('/'+FACES[index]):primary.append(row)
                for ptr in t['m_Children']:
                    ch=sf.objects[ptr['m_PathID']];a=ch.read_typetree();cg=a['m_GameObject']['m_PathID'];amin=a['m_AnchorMin'];amax=a['m_AnchorMax'];p=a['m_Pivot'];s=a['m_LocalScale'];at=a['m_AnchoredPosition'];d=a['m_SizeDelta']
                    cw=w*(amax['x']-amin['x'])+d['x'];chh=h*(amax['y']-amin['y'])+d['y'];dx=(amin['x']+p['x']*(amax['x']-amin['x'])-.5)*w+at['x']+(.5-p['x'])*cw*s['x'];dy=(amin['y']+p['y']*(amax['y']-amin['y'])-.5)*h+at['y']+(.5-p['y'])*chh*s['y']
                    visit(cg,a,cw,chh,sx*s['x'],sy*s['y'],x+sx*dx,y+sy*dy)
            visit(root,rect,*[rect['m_SizeDelta'][k] for k in 'xy'],*[rect['m_LocalScale'][k] for k in 'xy'],0.,0.)
        assert len(primary)==1 and any(row[1]==index for row in rows),(key,primary);faces.extend(primary)
    return dict(faces=faces,hits=rows)
