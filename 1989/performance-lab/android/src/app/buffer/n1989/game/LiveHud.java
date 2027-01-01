package app.buffer.n1989.game;

import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
import app.buffer.n1989.game.HudGeometry.Pad;
import org.json.JSONArray;
import org.json.JSONException;
import java.io.InputStream;

/** Full-size, game-local placement board. Chrome floats above the board; opening
 * a slider never re-scales the positions or hit rectangles. Drag edits a draft. */
final class LiveHud {
    static final String STORE_KEY="hud.layout.1";
    static final String[] KEYS={"Joystick","Settings","Crouch","Main","Drop","Use"};
    private static final String[] NAMES={"Move","Pause","Crouch","Interact","Drop","Use"};
    private final StatsActivity host;private final FrameLayout root;private final HudGeometry geometry;private final Bitmap[] images=new Bitmap[6];
    private final boolean better;private Pad[] draft,current;private boolean inRoom,fromPause,sync;private final boolean[] positioned=new boolean[6],scaled=new boolean[6],faded=new boolean[6];private int selected=-1;
    private FrameLayout page,field,modal;private LinearLayout controls,inspector;private final HudFace[] tiles=new HudFace[6];private SeekBar size,alpha;private TextView label;
    LiveHud(StatsActivity h,FrameLayout root,HudGeometry geometry,boolean better){host=h;this.root=root;this.geometry=geometry;this.better=better;current=better?saved():decode(null);}
    String status(){return host.getSharedPreferences(PlayerPanel.STORE,0).contains(STORE_KEY)?"Controls: saved for gameplay":"Controls: installed layout";}
    boolean open(){return page!=null;}
    private Pad floating,nativeStick;private int floatPulse;private final int[][] offset={new int[3],new int[3]};
    Pad pad(int i){return i==0?(floating!=null?floating:baseStick()):current[i];}
    Pad baseStick(){return nativeStick!=null?nativeStick:current[0];}
    private void readStockStick(){
        nativeStick=null;
        if(current[0].moved || better && host.panel.prefs.getBoolean("hud.reset",false))return;
        android.content.SharedPreferences p=GameSession.unityStore(host,false);
        try{if(p!=null && p.getInt("CustomizedJoystick",0)==1)
            nativeStick=Pad.nativeStick(p.getFloat("JoystickX",Float.NaN),p.getFloat("JoystickY",Float.NaN),root.getWidth(),root.getHeight(),current[0]);
        }catch(ClassCastException different){/* Not the stock scalar layout. Don't write or guess. */}
    }
    private void paintOffset(float dx,float dy){
        Pad base=baseStick();HudGeometry.Box box=geometry.faces[0];float k=box.k(root.getHeight(),base);
        for(int a=0;a<2;a++){
            float distance=a==0?dx:-dy;int[] next=distance==0?new int[3]:TouchRoute.digits(distance,k*(a==0?box.w:box.h));
            for(int d=0;d<3;d++)if(next[d]!=offset[a][d]){
                host.unity("1989 float "+(a==0?"x":"y")+d+":"+next[d],"set_text",Integer.toString(++floatPulse));offset[a][d]=next[d];
            }
        }
    }
    void floatStick(float x,float y){int w=root.getWidth(),h=root.getHeight();Pad p=new Pad();p.moved=true;p.x=x/w;p.y=y/h;p.size=current[0].size;p.alpha=current[0].alpha;floating=p;
        HudGeometry.Box box=geometry.faces[0];paintOffset(x-box.cx(w,h,baseStick()),y-box.cy(h,baseStick()));
    }
    void restoreStick(){if(floating!=null){floating=null;paintOffset(0,0);}}
    void atTitle(){inRoom=false;floating=nativeStick=null;for(int[] axis:offset)java.util.Arrays.fill(axis,0);for(boolean[] changed:new boolean[][]{positioned,scaled,faded})java.util.Arrays.fill(changed,false);}
    void atCanvas(int pad){inRoom=true;if(better){current=saved();if(pad>=0)applyOne(pad,current[pad]);else for(int i:new int[]{1,3,4,5})applyOne(i,current[i]);}if(pad<=0)readStockStick();}
    private Pad[] saved(){return decode(host.getSharedPreferences(PlayerPanel.STORE,0).getString(STORE_KEY,host.hudSeed()));}
    private static Pad[] decode(String text){
        Pad[] p=new Pad[6];JSONArray rows=null;try{if(text!=null&&!text.isEmpty())rows=new JSONArray(text);}catch(JSONException ignored){}
        for(int i=0;i<6;i++){Pad v=p[i]=new Pad();v.x=v.y=.5f;v.size=v.alpha=100;
            if(rows!=null)try{JSONArray r=rows.getJSONArray(i);double x=r.getDouble(0),y=r.getDouble(1);int s=r.getInt(2),a=r.getInt(3);if(x>=0&&x<=1&&y>=0&&y<=1&&s>=50&&s<=200&&a>=0&&a<=100){v.x=(float)x;v.y=(float)y;v.size=step(s);v.alpha=step(a);v.moved=r.getBoolean(4);}}catch(JSONException ignored){}
        }return p;
    }
    private static String encode(Pad[] pads){JSONArray a=new JSONArray();try{for(Pad p:pads)a.put(new JSONArray().put((double)p.x).put((double)p.y).put(p.size).put(p.alpha).put(p.moved));}catch(JSONException invalid){throw new IllegalStateException(invalid);}return a.toString();}
    private static int step(int n){return Math.round(n/5f)*5;}
    private void send(int i,String axis,String value){String target="1989 "+KEYS[i]+" "+axis;host.unity(target,"SetTextWithoutNotify","_");host.unity(target,"set_text",value);}
    private void applyOne(int i,Pad v){
        if(v.moved){send(i,"x","x"+Math.round(v.x*256));send(i,"y","y"+Math.round((1-v.y)*256));send(i,"z","align");}
        else if(positioned[i]||better&&host.panel.prefs.getBoolean("hud.reset",false)){send(i,"x","x128");send(i,"y","y128");send(i,"z","authored");}
        // Don't start an animation on untouched stock appearance. In particular
        // an identity stick must remain the game's own visible, sized touch disk.
        if(v.size!=100||scaled[i])send(i,"s","s"+step(v.size));
        if(v.alpha!=100||faded[i])send(i,"a","a"+step(v.alpha));
        positioned[i]=v.moved;scaled[i]=v.size!=100;faded[i]=v.alpha!=100;
    }
    private void apply(Pad[] p){if(inRoom)for(int i=0;i<p.length;i++)applyOne(i,p[i]);}
    private int dp(int n){return host.panelDp(n);}
    private Button button(LinearLayout bar,String name,Runnable fn){Button b=host.panel.button(name,fn);b.setTextSize(15);b.setMinWidth(0);b.setMinimumWidth(0);b.setPadding(dp(9),0,dp(9),0);bar.addView(b,-2,dp(40));return b;}
    private static float clamp(float x,float a,float b){return Math.max(a,Math.min(x,b));}
    /** Size the tiles in Android's measure pass. Changing LayoutParams from an
     * onLayout callback could leave six full-field ImageViews until the next edit. */
    private final class Board extends FrameLayout {
        Board(){super(host);}
        @Override protected void onMeasure(int ws,int hs){
            int w=MeasureSpec.getSize(ws),h=MeasureSpec.getSize(hs);setMeasuredDimension(w,h);
            for(int i=0;i<tiles.length;i++){
                HudFace tile=tiles[i];if(tile==null||tile.getParent()!=this)continue;
                HudGeometry.Box box=geometry.faces[i];float k=box.k(h,draft[i]);int tw=Math.max(1,Math.round(box.w*k)),th=Math.max(1,Math.round(box.h*k));
                tile.measure(MeasureSpec.makeMeasureSpec(tw,MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(th,MeasureSpec.EXACTLY));
            }
        }
        @Override protected void onLayout(boolean changed,int l,int t,int r,int b){
            for(int i=0;i<tiles.length;i++){
                HudFace tile=tiles[i];if(tile==null||tile.getParent()!=this)continue;
                int w=tile.getMeasuredWidth(),h=tile.getMeasuredHeight();HudGeometry.Box box=geometry.faces[i];int x=Math.round(box.cx(getWidth(),getHeight(),draft[i])-w*.5f),y=Math.round(box.cy(getHeight(),draft[i])-h*.5f);
                tile.layout(x,y,x+w,y+h);
            }
        }
    }
    void edit(boolean pause){
        if(open())return;fromPause=pause;
        // The Pause entry is itself dispatched by the active gameplay scene.
        if(pause)inRoom=true;
        draft=saved();selected=-1;page=new FrameLayout(host);page.setClickable(true);root.addView(page,-1,-1);
        field=new Board();field.setBackgroundColor(0xff20242a);field.setClipChildren(true);field.setContentDescription("HUD play area");page.addView(field,-1,-1);
        for(int i=0;i<6;i++){final int id=i;if(images[i]==null)try(InputStream in=host.getAssets().open("1989-ui/pad-"+KEYS[i]+".png")){images[i]=BitmapFactory.decodeStream(in);}catch(java.io.IOException ignored){}
            HudFace tile=tiles[i]=new HudFace(host,images[i],i>=4);tile.setContentDescription(NAMES[i]+" control");tile.setFocusable(true);field.addView(tile);tile.setOnClickListener(v->inspect(id));
            tile.setOnTouchListener(new View.OnTouchListener(){float gripX,gripY,downX,downY;boolean dragging;int pointer=-1;
                @Override public boolean onTouch(View v,MotionEvent e){int action=e.getActionMasked();if(action==MotionEvent.ACTION_DOWN){pointer=e.getPointerId(0);downX=e.getRawX();downY=e.getRawY();gripX=downX-v.getX();gripY=downY-v.getY();dragging=false;return true;}
                    if(action==MotionEvent.ACTION_CANCEL){pointer=-1;return true;}if(pointer<0||pointer!=e.getPointerId(0))return true;
                    if(action==MotionEvent.ACTION_MOVE||action==MotionEvent.ACTION_UP){float x=e.getRawX(),y=e.getRawY();if(!dragging && Math.hypot(x-downX,y-downY)>ViewConfiguration.get(host).getScaledTouchSlop()){dragging=true;hideInspector();}
                        if(dragging){float w=field.getWidth(),h=field.getHeight(),rw=v.getWidth()/2f,rh=v.getHeight()/2f;Pad p=draft[id];HudGeometry.Box box=geometry.faces[id];float k=box.k((int)h,p);
                            p.x=clamp((clamp(x-gripX+rw,rw,w-rw)-box.dx*k)/w,0,1);p.y=clamp((clamp(y-gripY+rh,rh,h-rh)-box.dy*k)/h,0,1);p.moved=true;field.requestLayout();}
                        if(action==MotionEvent.ACTION_UP){pointer=-1;if(!dragging)v.performClick();}return true;}return true;}});
        }
        controls=new LinearLayout(host);page.addView(controls,new FrameLayout.LayoutParams(-2,-2,Gravity.TOP|Gravity.CENTER_HORIZONTAL));
        button(controls,"Discard",this::dismiss);button(controls,"Select control",()->{PopupMenu menu=new PopupMenu(host,controls);for(int i=0;i<6;i++)menu.getMenu().add(0,i,i,NAMES[i]);menu.setOnMenuItemClickListener(item->{inspect(item.getItemId());return true;});menu.show();});
        button(controls,"Reset controls",this::confirmReset);button(controls,"Save",()->save(false));place();
    }
    private void save(boolean reset){Pad[] next=reset?decode(null):draft;String value=encode(next);android.content.SharedPreferences.Editor e=host.panel.prefs.edit().putString(STORE_KEY,value);if(reset)e.putBoolean("hud.reset",true);
        if(!e.commit()){host.toast("Layout was not saved.");return;}current=next;readStockStick();apply(current);dismiss();host.toast(reset?"Default controls restored.":"Saved in this game.");}
    private void confirmReset(){hideInspector();modal=new FrameLayout(host);modal.setClickable(true);modal.setBackgroundColor(0xc0000000);page.addView(modal,-1,-1);
        LinearLayout box=new LinearLayout(host);box.setOrientation(1);modal.addView(box,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));box.addView(host.panel.text("Reset controls? Are you sure?",22));box.addView(host.panel.text("Restore all six positions, sizes and opacities.",16));LinearLayout bar=new LinearLayout(host);bar.setGravity(Gravity.CENTER);box.addView(bar);button(bar,"Cancel",this::closeReset);button(bar,"Yes, I'm sure",()->save(true));}
    private void closeReset(){if(modal!=null){page.removeView(modal);modal=null;}}
    private void inspect(int id){hideInspector();selected=id;tiles[id].bringToFront();inspector=new LinearLayout(host);inspector.setOrientation(1);inspector.setBackground(host.panel.surface(0xe5181818,true));inspector.setClickable(true);
        FrameLayout.LayoutParams pos=new FrameLayout.LayoutParams(Math.min(dp(390),field.getWidth()),-2,(tiles[id].getY()>field.getHeight()/2f?Gravity.TOP:Gravity.BOTTOM)|Gravity.CENTER_HORIZONTAL);if((pos.gravity&Gravity.VERTICAL_GRAVITY_MASK)==Gravity.TOP)pos.topMargin=dp(40);page.addView(inspector,pos);
        label=host.panel.text(NAMES[id],15);inspector.addView(label);LinearLayout bar=new LinearLayout(host);inspector.addView(bar);size=slider(bar,"Scale",30,true);bar=new LinearLayout(host);inspector.addView(bar);alpha=slider(bar,"Opacity",20,false);bar=new LinearLayout(host);bar.setGravity(Gravity.CENTER);inspector.addView(bar);button(bar,"Apply to all",()->{for(Pad p:draft){p.size=draft[selected].size;p.alpha=draft[selected].alpha;}refresh();});button(bar,"Done",this::hideInspector);refresh();}
    private void hideInspector(){if(inspector!=null){page.removeView(inspector);inspector=null;}selected=-1;place();}
    private void nudge(LinearLayout bar,String name,boolean scaling,int delta){
        Button b=button(bar,delta<0?"−":"+",()->{if(selected<0)return;Pad p=draft[selected];if(scaling)p.size=Math.max(50,Math.min(200,p.size+delta));else p.alpha=Math.max(0,Math.min(100,p.alpha+delta));refresh();});
        b.setContentDescription((delta<0?"Decrease ":"Increase ")+name.toLowerCase(java.util.Locale.ROOT));b.setMinimumWidth(dp(36));
    }
    private SeekBar slider(LinearLayout bar,String name,int max,boolean scaling){
        TextView t=new TextView(host);t.setTextColor(Color.WHITE);t.setText(host.panel.face(" "+name));bar.addView(t);nudge(bar,name,scaling,-5);
        SeekBar s=new SeekBar(host);s.setMax(max);bar.addView(s,new LinearLayout.LayoutParams(0,dp(42),1));nudge(bar,name,scaling,5);
        s.setThumbTintList(android.content.res.ColorStateList.valueOf(Color.WHITE));s.setProgressTintList(android.content.res.ColorStateList.valueOf(Color.WHITE));
        s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar v){}public void onStopTrackingTouch(SeekBar v){}
            public void onProgressChanged(SeekBar v,int n,boolean user){if(user&&!sync && selected>=0){if(scaling)draft[selected].size=50+n*5;else draft[selected].alpha=n*5;refresh();}}});return s;
    }
    private void refresh(){Pad p=draft[selected];sync=true;size.setProgress(Math.round((p.size-50)/5f));alpha.setProgress(Math.round(p.alpha/5f));size.setContentDescription("Scale: "+p.size+"%");alpha.setContentDescription("Opacity: "+p.alpha+"%");sync=false;
        label.setText(host.panel.face(NAMES[selected]+"   ·   Scale "+p.size+"%   Opacity "+p.alpha+"%"));place();}
    private void place(){if(!open())return;for(int i=0;i<tiles.length;i++){
        Pad p=draft[i];HudFace v=tiles[i];v.opacity(Math.round(255*p.alpha/100f));GradientDrawable edge=new GradientDrawable();edge.setColor(0);
        if(i==selected||p.alpha<15)edge.setStroke(dp(1),i==selected?Color.WHITE:Color.GRAY);v.setBackground(edge);
    }field.requestLayout();}
    void dismiss(){if(open()){root.removeView(page);page=null;inspector=null;modal=null;host.leaveHud(!fromPause);}}
    boolean cancel(){if(!open())return false;if(modal!=null)closeReset();else if(inspector!=null)hideInspector();else dismiss();return true;}
}
