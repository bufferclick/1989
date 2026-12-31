package app.buffer.n1989.game;

import android.os.Handler;
import android.os.Looper;
import android.util.SparseArray;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import java.util.ArrayDeque;
import java.util.HashSet;

/** Optional host routing for the signed game's real touch stream. Leave look
 * samples, other pointer IDs, action indices and lifetimes alone. Ask the scene
 * once on a potential hit: a hidden action must not reserve a camera dead zone.
 * No timer or Unity message during ordinary look/move, and no global input hook. */
final class GameplayTouches {
    private final StatsActivity host; private final View root;private final GameSession game;private final LiveHud hud;
    private final Handler main=new Handler(Looper.getMainLooper());private final SparseArray<TouchRoute> owners=new SparseArray<>();
    private final ArrayDeque<MotionEvent> queue=new ArrayDeque<>();private final HashSet<Integer> active=new HashSet<>();
    private boolean room,waiting,stale,play,menu;private int probe;private int w,h;private float x,y;
    GameplayTouches(StatsActivity a,View root,GameSession game,LiveHud hud){host=a;this.root=root;this.game=game;this.hud=hud;}
    void room(boolean value){room=value;if(!value)cancel();}
    void cancel(){main.removeCallbacks(expired);if(waiting)stale=true;waiting=false;owners.clear();while(!queue.isEmpty())queue.remove().recycle();}
    private final Runnable expired=()->{if(waiting){stale=true;finish(false);}};
    private boolean zone(){return game.dynamicStick&&TouchRoute.zone(host.panel.prefs.getInt("stick.zone",0),x,y,w,h);}
    private boolean hit(HudGeometry.Box b){return b.contains(x,y,w,h,hud.layout()[b.family]);}
    private void ask(String target){host.unity("1989 touch "+target,"set_text",Integer.toString(probe));}
    boolean dispatch(MotionEvent e){
        if(!room || !e.isFromSource(InputDevice.SOURCE_TOUCHSCREEN))return host.normalTouch(e);
        int act=e.getActionMasked();if(waiting){queue.add(MotionEvent.obtain(e));if(queue.size()>=64||act==MotionEvent.ACTION_CANCEL)expired.run();return true;}
        if(act==MotionEvent.ACTION_DOWN)owners.clear();
        if(!stale && (act==MotionEvent.ACTION_DOWN||act==MotionEvent.ACTION_POINTER_DOWN)){
            int i=e.getActionIndex();w=root.getWidth();h=root.getHeight();x=e.getX(i);y=e.getY(i);
            if(w>0&&h>0){boolean candidate=zone();for(HudGeometry.Box b:game.geometry.hits)candidate|=hit(b);
                if(candidate){queue.add(MotionEvent.obtain(e));active.clear();menu=play=false;waiting=true;++probe;
                    ask("play");ask("pause");ask("editing");for(HudGeometry.Box b:game.geometry.hits)if(hit(b) || (zone()&&b.family==0))ask(Integer.toString(b.go));
                    ask("end");main.postDelayed(expired,160);return true;}
            }
        }
        return deliver(e);
    }
    void reply(String key){if(key.equals("end")){if(stale)stale=false;else if(waiting)finish(true);return;}if(!waiting)return;
        if(key.equals("play"))play=true;else if(key.equals("pause")||key.equals("editing"))menu=true;
        else try{active.add(Integer.parseInt(key));}catch(NumberFormatException ignored){} }
    private void finish(boolean answered){main.removeCallbacks(expired);waiting=false;MotionEvent first=queue.remove();int id=first.getPointerId(first.getActionIndex());
        if(answered&&play&&!menu){HudGeometry.Box button=null;boolean stickHere=false,stickActive=false,stickBusy=false;
            for(HudGeometry.Box b:game.geometry.hits)if(active.contains(b.go)){if(b.family==0){stickActive=true;stickHere|=hit(b);}else if(hit(b))button=b;}
            for(int j=0;j<owners.size();j++)stickBusy|=owners.valueAt(j).stick;
            if(button!=null){if(game.buttonDrag)owners.put(id,new TouchRoute(false,x,y,x,y,0));}
            else if(!stickBusy && stickActive && (stickHere||zone())){HudGeometry.Box b=game.geometry.faces[0];HudGeometry.Pad p=hud.layout()[0];
                // Keep the ordinary stick's physical down and its native drag. A
                // zone starts neutral at the actual stick and stays within its disk.
                float cx=b.cx(w,h,p),cy=b.cy(h,p);if(!stickHere)owners.put(id,new TouchRoute(true,x,y,cx,cy,b.w*b.k(h,p)*.48f));
                else owners.put(id,new TouchRoute(true,x,y,x,y,Float.POSITIVE_INFINITY));}
        }
        // A second DOWN in this batch needs its own active decision. Drain a
        // detached list so its pending events cannot be replayed twice.
        ArrayDeque<MotionEvent> rest=new ArrayDeque<>(queue);queue.clear();try{deliver(first);}finally{first.recycle();}
        while(!rest.isEmpty()){MotionEvent next=rest.remove();try{dispatch(next);}finally{next.recycle();}}
    }
    private boolean deliver(MotionEvent e){int a=e.getActionMasked();if(owners.size()==0)return host.normalTouch(e);
        int n=e.getPointerCount();MotionEvent.PointerProperties[] props=new MotionEvent.PointerProperties[n];MotionEvent.PointerCoords[] coords=new MotionEvent.PointerCoords[n];
        for(int i=0;i<n;i++){props[i]=new MotionEvent.PointerProperties();e.getPointerProperties(i,props[i]);coords[i]=new MotionEvent.PointerCoords();}
        MotionEvent out=null;int samples=e.getHistorySize();try{for(int t=0;t<=samples;t++){
            for(int i=0;i<n;i++){MotionEvent.PointerCoords p=coords[i];if(t==samples)e.getPointerCoords(i,p);else e.getHistoricalPointerCoords(i,t,p);TouchRoute o=owners.get(props[i].id);
                if(o!=null){float px=p.x,py=p.y;p.x=o.coordinate(px,py,true);p.y=o.coordinate(px,py,false);}}
            long time=t==samples?e.getEventTime():e.getHistoricalEventTime(t);
            if(out==null)out=MotionEvent.obtain(e.getDownTime(),time,e.getAction(),n,props,coords,e.getMetaState(),e.getButtonState(),e.getXPrecision(),e.getYPrecision(),e.getDeviceId(),e.getEdgeFlags(),e.getSource(),e.getFlags());else out.addBatch(time,coords,e.getMetaState());}
            return host.normalTouch(out);
        }finally{if(out!=null)out.recycle();if(a==MotionEvent.ACTION_UP||a==MotionEvent.ACTION_CANCEL)owners.clear();else if(a==MotionEvent.ACTION_POINTER_UP)owners.remove(e.getPointerId(e.getActionIndex()));}
    }
}
