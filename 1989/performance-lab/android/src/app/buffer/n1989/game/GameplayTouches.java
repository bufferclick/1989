package app.buffer.n1989.game;

import android.os.Handler;
import android.os.Looper;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import java.util.ArrayList;
import java.util.HashSet;

/** Own contacts at DOWN, not by the current Android action index. An unresolved
 * contextual hand can wait for Unity; it must never stall already walking or
 * looking fingers. Only exposed contacts enter the one native Unity stream. */
final class GameplayTouches {
    private final StatsActivity host;private final View root;private final GameSession game;private final LiveHud hud;
    private final Handler main=new Handler(Looper.getMainLooper());
    private static final int NATIVE=0,LOOK=1,STICK=2,BUTTON=3,POSTURE=4,IGNORE=5,QUERY=6,LATER_LOOK=7;
    private static final class Finger {
        final int id;final float x,y;final MotionEvent.PointerProperties prop=new MotionEvent.PointerProperties();final MotionEvent.PointerCoords point=new MotionEvent.PointerCoords();
        int role,posture;TouchRoute route;boolean lifted,zone;
        Finger(MotionEvent e,int i){id=e.getPointerId(i);x=e.getX(i);y=e.getY(i);e.getPointerProperties(i,prop);e.getPointerCoords(i,point);}
    }
    private final ArrayList<Finger> fingers=new ArrayList<>(),nativeOrder=new ArrayList<>();private final HashSet<Integer> active=new HashSet<>();
    private Finger look,walk,query;private boolean room,paused,routing,discard,stale,play,menu;private int posture,probe;
    private long down,time;private int meta,buttons,device,edges,source,flags;private float xp,yp;
    GameplayTouches(StatsActivity a,View root,GameSession game,LiveHud hud){host=a;this.root=root;this.game=game;this.hud=hud;}
    void room(boolean on){if(!on){cancel();room=stale=paused=false;posture=0;}else room=true;}
    void canvas(int pad){room(true);if(pad==0)trace("stick canvas");}
    void cancel(){if(!nativeOrder.isEmpty())emit(MotionEvent.ACTION_CANCEL,null,null);if(walk!=null)hud.restoreStick();if(query!=null)stale=true;main.removeCallbacks(queryTimeout);fingers.clear();nativeOrder.clear();query=walk=look=null;discard=routing;}
    private Finger get(int id){for(Finger f:fingers)if(f.id==id && !f.lifted)return f;return null;}
    private void ask(String receiver){host.unity("1989 touch "+receiver,"set_text",Integer.toString(probe));}
    private boolean hit(Finger f,HudGeometry.Box b){return b.contains(f.x,f.y,root.getWidth(),root.getHeight(),hud.pad(b.family));}
    boolean dispatch(MotionEvent e){
        if(!e.isFromSource(InputDevice.SOURCE_TOUCHSCREEN))return host.normalTouch(e);
        int a=e.getActionMasked(),i=e.getActionIndex();
        if(a==MotionEvent.ACTION_DOWN){cancel();routing=room&&!paused;discard=false;}
        if(!routing)return host.normalTouch(e);if(discard)return true;
        time=e.getEventTime();meta=e.getMetaState();buttons=e.getButtonState();device=e.getDeviceId();edges=e.getEdgeFlags();source=e.getSource();flags=e.getFlags();xp=e.getXPrecision();yp=e.getYPrecision();
        for(Finger f:nativeOrder){int j=e.findPointerIndex(f.id);if(j>=0)e.getPointerCoords(j,f.point);}
        for(Finger f:fingers)if(!nativeOrder.contains(f)&&!f.lifted){int j=e.findPointerIndex(f.id);if(j>=0)e.getPointerCoords(j,f.point);}
        if(a==MotionEvent.ACTION_CANCEL){cancel();return true;}
        if(a==MotionEvent.ACTION_DOWN||a==MotionEvent.ACTION_POINTER_DOWN){Finger f=new Finger(e,i);fingers.add(f);classify(f);}
        else if(a==MotionEvent.ACTION_POINTER_UP||a==MotionEvent.ACTION_UP){Finger f=get(e.getPointerId(i));if(f!=null){f.lifted=true;if(f.role!=QUERY && f.role!=LATER_LOOK)release(f);} }
        else if(a==MotionEvent.ACTION_MOVE && !nativeOrder.isEmpty())emit(a,null,e);
        return true;
    }
    private void classify(Finger f){
        boolean stick=false,button=false,gear=false,crouch=false;for(HudGeometry.Box b:game.geometry.hits)if(hit(f,b)){
            if(b.family==0)stick=true;else {button=true;gear|=b.family==1;crouch|=b.family==2&&b.go==posture;}}
        f.zone=game.dynamicStick && TouchRoute.zone(host.panel.prefs.getInt("stick.zone",0),f.x,f.y,root.getWidth(),root.getHeight());
        if(crouch && (game.buttonDrag||walk!=null)){f.role=POSTURE;f.posture=posture;return;}
        if(gear){button(f);return;}
        if(!button && (stick || walk!=null && game.geometry.faces[0].contains(f.x,f.y,root.getWidth(),root.getHeight(),hud.baseStick()))){if(walk!=null){f.role=IGNORE;return;}if(f.zone)mount(f);else{walk=f;f.role=STICK;begin(f);}return;}
        if(button && (game.buttonDrag||f.zone)){if(stale){fallbackButton(f);return;}f.role=QUERY;nextQuery();return;}
        if(f.zone && walk==null){mount(f);return;}open(f);
    }
    private void button(Finger f){f.role=BUTTON;if(game.buttonDrag)f.route=new TouchRoute(false,f.x,f.y,f.x,f.y,0);begin(f);}
    // No reply is not evidence that the region was empty. A lost selector reply
    // may cost this contact a look, but must never let a button drag move the camera.
    private void fallbackButton(Finger f){if(look!=null){f.role=IGNORE;if(f.lifted)release(f);}else button(f);}
    private void open(Finger f){if(!game.buttonDrag){f.role=NATIVE;begin(f);return;}
        // An older potential hand may turn out to be this gesture's first look.
        for(Finger older:fingers){if(older==f)break;if(older.role==QUERY){f.role=LATER_LOOK;return;}}
        if(look==null){look=f;f.role=LOOK;begin(f);}else {f.role=IGNORE;if(f.lifted)release(f);}
    }
    private void mount(Finger f){
        if(f.lifted){release(f);return;}walk=f;f.role=STICK;int w=root.getWidth(),h=root.getHeight();
        // Acquire the ORIGINAL raycaster at its native centre immediately. The
        // emitted MOVE stays relative to this same centre for the whole gesture;
        // rendering/late Unity messages cannot restart or consume the touch.
        HudGeometry.Pad p=hud.baseStick();HudGeometry.Box b=game.geometry.faces[0];
        f.route=new TouchRoute(true,f.x,f.y,b.cx(w,h,p),b.cy(h,p),b.w*b.k(h,p)*.48f);
        // Queue the face move at DOWN, before Unity receives its first pointer.
        hud.floatStick(f.x,f.y);begin(f);trace("float begin");
    }
    private void trace(String s){if(android.util.Log.isLoggable("RotoControls",android.util.Log.DEBUG))android.util.Log.d("RotoControls","Route: "+s);}
    private void nextQuery(){if(query!=null||stale)return;for(Finger f:fingers)if(f.role==QUERY){query=f;active.clear();menu=play=false;++probe;ask("play");ask("pause");ask("editing");for(HudGeometry.Box b:game.geometry.hits)if(hit(f,b))ask(Integer.toString(b.go));ask("end");main.postDelayed(queryTimeout,400);return;}}
    private final Runnable queryTimeout=()->{if(query!=null){stale=true;resolve(false);}};
    private void resolve(boolean answered){main.removeCallbacks(queryTimeout);Finger f=query;query=null;boolean btn=false,stick=false;
        if(answered && play && !menu)for(HudGeometry.Box b:game.geometry.hits)if(active.contains(b.go)){btn|=b.family!=0;stick|=b.family==0;}
        if(!answered)fallbackButton(f);else if(btn)button(f);else if(stick && walk==null){if(f.zone)mount(f);else{walk=f;f.role=STICK;begin(f);}}else if(answered && play && !menu && f.zone && walk==null)mount(f);else open(f);
        for(Finger later:new ArrayList<>(fingers))if(stale&&later.role==QUERY)fallbackButton(later);else if(later.role==LATER_LOOK)open(later);nextQuery();
    }
    void reply(String key){
        if(key.equals("leaving")){room(false);return;}if(key.equals("paused")){paused=true;cancel();return;}if(key.equals("resumed")){paused=false;return;}
        if(key.startsWith("posture-")){try{posture=Integer.parseInt(key.substring(8));}catch(NumberFormatException ignored){}return;}
        if(key.equals("end")){if(stale){stale=false;nextQuery();}else if(query!=null)resolve(true);return;}if(query==null)return;
        if(key.equals("play"))play=true;else if(key.equals("pause")||key.equals("editing"))menu=true;else try{active.add(Integer.parseInt(key));}catch(NumberFormatException ignored){}
    }
    private void begin(Finger f){
        nativeOrder.add(f);int n=nativeOrder.size();if(n==1)down=time;emit(n==1?MotionEvent.ACTION_DOWN:MotionEvent.ACTION_POINTER_DOWN|(n-1)<<8,f,null);
        if(f.lifted)release(f);else if(f.point.x!=f.x||f.point.y!=f.y)emit(MotionEvent.ACTION_MOVE,null,null);
    }
    private void release(Finger f){int idx=nativeOrder.indexOf(f);if(idx>=0){emit(nativeOrder.size()==1?MotionEvent.ACTION_UP:MotionEvent.ACTION_POINTER_UP|idx<<8,null,null);nativeOrder.remove(idx);}
        if(f.role==POSTURE){++probe;ask("press "+f.posture);}if(f==walk){walk=null;hud.restoreStick();trace("walk end");}if(f==look)look=null;fingers.remove(f);
    }
    /** Removing an unowned look finger must not turn its UP into the walk or
     * camera owner's UP. Rebuild action indices in native birth order. */
    private void emit(int action,Finger start,MotionEvent move){int n=nativeOrder.size();if(n==0)return;
        MotionEvent.PointerProperties[] props=new MotionEvent.PointerProperties[n];MotionEvent.PointerCoords[] coords=new MotionEvent.PointerCoords[n];for(int i=0;i<n;i++){props[i]=nativeOrder.get(i).prop;coords[i]=new MotionEvent.PointerCoords();}
        MotionEvent out=null;int history=move==null?0:move.getHistorySize();try{for(int k=0;k<=history;k++){
            long t=k==history?time:move.getHistoricalEventTime(k);if(t<down)continue;
            for(int i=0;i<n;i++){Finger f=nativeOrder.get(i);MotionEvent.PointerCoords p=coords[i];if(k==history)p.copyFrom(f.point);else move.getHistoricalPointerCoords(move.findPointerIndex(f.id),k,p);float x=start==f?f.x:p.x,y=start==f?f.y:p.y;
                p.x=f.route==null?x:f.route.coordinate(x,y,true);p.y=f.route==null?y:f.route.coordinate(x,y,false);}
            if(out==null)out=MotionEvent.obtain(down,t,action,n,props,coords,meta,buttons,xp,yp,device,edges,source,flags);else out.addBatch(t,coords,meta);
        }if(out!=null)host.normalTouch(out);}finally{if(out!=null)out.recycle();}
    }
}
