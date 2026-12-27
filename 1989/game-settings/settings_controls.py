"""Find a control on the signed game's own Android dialog, never in a different app."""
import re, time


def game_control(r,p,text, *, checked=None):
    # Read or scroll only the game-owned page. A refreshed page can keep its
    # scroll position, and a Files result can arrive before the bridge reply.
    end=time.monotonic()+30;swipes=0
    while time.monotonic()<end:
        nodes=[n for n in r.ui.tree() if n.get('package')==p]
        hits=[n for n in nodes if text in (n.get('text'),n.get('content-desc'))]
        if hits:
            for n in hits:
                if n.get('enabled')=='true' and (checked is None or n.get('checked')==checked):return n
            continue
        viewport=next((n for n in nodes if n.get('scrollable')=='true'),None)
        if viewport is not None and r.base.foreground()==p:
            l,t,u,b=map(int,re.findall(r'-?\d+',viewport.get('bounds')));x=(l+u)//2
            y1,y2=t+(b-t)*4//5,t+(b-t)//5
            if (swipes//3)%2:y1,y2=y2,y1
            r.shell('input','swipe',*map(str,(x,y1,x,y2,260)));swipes+=1
    raise AssertionError(f'Game control not ready: {text} (checked={checked})')
