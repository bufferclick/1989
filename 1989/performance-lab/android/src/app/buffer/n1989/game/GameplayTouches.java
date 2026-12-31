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
    private boolean room,paused,stickReady,crouchReady,waiting,stale,play,menu;private long started;private int probe,nativeStick=-1;private MotionEvent lastDown;private int w,h;private float x,y;
    GameplayTouches(StatsActivity a,View root,GameSession game,LiveHud hud){host=a;this.root=root;this.game=game;this.hud=hud;}
    void room(boolean value){if(!value){cancel();paused=stickReady=crouchReady=false;}if(!room && value)stale=false;room=value;}
    void canvas(int family){room(true);if(family==0)stickReady=true;if(family==2)crouchReady=true;}
    private boolean busyStick(){if(nativeStick>=0)return true;for(int j=0;j<owners.size();j++)if(owners.valueAt(j).stick)return true;return false;}
    private void ownZone(int id){HudGeometry.Box b=game.geometry.faces[0];HudGeometry.Pad p=hud.layout()[0];owners.put(id,new TouchRoute(true,x,y,b.cx(w,h,p),b.cy(h,p),b.w*b.k(h,p)*.48f));}
    void cancel(){nativeStick=-1;if(lastDown!=null){lastDown.setAction(MotionEvent.ACTION_CANCEL);try{host.normalTouch(lastDown);}finally{lastDown.recycle();lastDown=null;}}main.removeCallbacks(expired);if(waiting)stale=true;waiting=false;owners.clear();while(!queue.isEmpty())queue.remove().recycle();}
    private final Runnable expired=()->{if(waiting){stale=true;finish(false);}};
    private boolean zone(){return game.dynamicStick&&TouchRoute.zone(host.panel.prefs.getInt("stick.zone",0),x,y,w,h);}
    private boolean hit(HudGeometry.Box b){return b.contains(x,y,w,h,hud.layout()[b.family]);}
    private void ask(String target){host.unity("1989 touch "+target,"set_text",Integer.toString(probe));}
    boolean dispatch(MotionEvent e){
        if(!room || paused || !e.isFromSource(InputDevice.SOURCE_TOUCHSCREEN))return host.normalTouch(e);
        int act=e.getActionMasked();if(waiting){queue.add(MotionEvent.obtain(e));if(queue.size()>=64||act==MotionEvent.ACTION_CANCEL)expired.run();return true;}
        if(act==MotionEvent.ACTION_DOWN){owners.clear();nativeStick=-1;}
        if(act==MotionEvent.ACTION_DOWN||act==MotionEvent.ACTION_POINTER_DOWN){
            int i=e.getActionIndex();w=root.getWidth();h=root.getHeight();x=e.getX(i);y=e.getY(i);
            if(w>0&&h>0){boolean overStick=false,overButton=false,gear=false;int posture=0;
                for(HudGeometry.Box b:game.geometry.hits)if(hit(b)){if(b.family==0)overStick=true;else{overButton=true;gear|=b.family==1;if(b.family==2)posture++;}}
                // Never delay, re-coordinate or synthesize the ordinary joystick
                // gesture. Its ID only prevents an extra zone finger claiming it.
                if(game.dynamicStick && overStick && !overButton){nativeStick=e.getPointerId(i);return deliver(e);}
                int id=e.getPointerId(i);
                // Both posture faces share this interior. Pause and these two
                // postures are present in the active HUD independently of held
                // items. Contextual hands, DROP, USE and edge overlaps still
                // ask the live hierarchy; a hidden hand must remain a look area.
                if(game.buttonDrag && (gear || (crouchReady && posture==2))){owners.put(id,new TouchRoute(false,x,y,x,y,0));return deliver(e);}
                if(stickReady && !overButton && !overStick && zone() && !busyStick()){ownZone(id);return deliver(e);}
                if(!stale && ((game.buttonDrag && overButton) || (zone() && !busyStick()))){
                    queue.add(MotionEvent.obtain(e));active.clear();menu=play=false;waiting=true;++probe;started=android.os.SystemClock.uptimeMillis();
                    ask("play");ask("pause");ask("editing");for(HudGeometry.Box b:game.geometry.hits)if(hit(b) || (zone()&&b.family==0))ask(Integer.toString(b.go));
                    ask("end");main.postDelayed(expired,500);return true;}
            }
        }
        return deliver(e);
    }
    void reply(String key){
        if(key.equals("leaving")){room(false);return;}
        if(key.equals("paused")){paused=true;cancel();return;}
        if(key.equals("resumed")){paused=false;return;}
        if(key.equals("end")){if(stale)stale=false;else if(waiting)finish(true);return;}if(!waiting)return;
        if(key.equals("play"))play=true;else if(key.equals("pause")||key.equals("editing"))menu=true;
        else try{active.add(Integer.parseInt(key));}catch(NumberFormatException ignored){} }
    private void finish(boolean answered){main.removeCallbacks(expired);waiting=false;MotionEvent first=queue.remove();int id=first.getPointerId(first.getActionIndex());
        if(answered&&play&&!menu){HudGeometry.Box button=null;boolean stickHere=false,stickActive=false;
            for(HudGeometry.Box b:game.geometry.hits)if(active.contains(b.go)){if(b.family==0){stickActive=true;stickHere|=hit(b);}else if(hit(b))button=b;}
            if(button!=null){if(game.buttonDrag)owners.put(id,new TouchRoute(false,x,y,x,y,0));}
            else if(game.dynamicStick && !busyStick() && stickActive && (stickHere||zone())){if(stickHere)nativeStick=id;else ownZone(id);}
        }
        if(android.util.Log.isLoggable("RotoControls",android.util.Log.DEBUG))android.util.Log.d("RotoControls","Gameplay query answered="+answered+" play="+play+" menu="+menu+" active="+active.size()+" owner="+(owners.get(id)==null?"native":owners.get(id).stick?"stick":"button")+" elapsed="+(android.os.SystemClock.uptimeMillis()-started));
        // A second DOWN in this batch needs its own active decision. Drain a
        // detached list so its pending events cannot be replayed twice.
        ArrayDeque<MotionEvent> rest=new ArrayDeque<>(queue);queue.clear();try{deliver(first);}finally{first.recycle();}
        while(!rest.isEmpty()){MotionEvent next=rest.remove();try{dispatch(next);}finally{next.recycle();}}
    }
    private boolean deliver(MotionEvent e){int a=e.getActionMasked();
        if(a==MotionEvent.ACTION_DOWN || a==MotionEvent.ACTION_POINTER_DOWN){if(lastDown!=null)lastDown.recycle();lastDown=MotionEvent.obtainNoHistory(e);}
        if(a==MotionEvent.ACTION_CANCEL||a==MotionEvent.ACTION_UP){nativeStick=-1;if(lastDown!=null){lastDown.recycle();lastDown=null;}}
        else if(a==MotionEvent.ACTION_POINTER_UP && e.getPointerId(e.getActionIndex())==nativeStick)nativeStick=-1;
        if(owners.size()==0)return host.normalTouch(e);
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
