package app.buffer.n1989.game;

import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
import org.json.JSONArray;
import org.json.JSONException;
import java.io.InputStream;

/** The editor is a projection of the play rectangle, not six substitute gameplay
 * listeners. Test resumes the actual game with a process-only draft. Only Save
 * writes the six rows. Neither testing nor saving calls the APK builder. */
final class LiveHud {
    static final String STORE_KEY="hud.layout.1";
    static final String[] KEYS={"Joystick","Settings","Crouch","Main","Drop","Use"};
    private static final String[] NAMES={"Move","Pause","Crouch","Interact","Drop","Use"};
    private static final float[][] STOCK={{.146f,.725f,.255f,.255f},{.044f,.083f,.119f,.119f},{.115f,.230f,.19f,.205f},{.89f,.338f,.19f,.19f},{.5f,.863f,.17f,.073f},{.882f,.665f,.17f,.073f}};
    private final StatsActivity host;private final FrameLayout root;private final Bitmap[] images=new Bitmap[6];
    private static final class Pad {float x,y;int size,alpha;boolean moved;}
    private Pad[] draft,trial;private boolean inRoom,fromPause,sync;private final boolean[] positioned=new boolean[6],scaled=new boolean[6],faded=new boolean[6];private int selected;
    private LinearLayout page;private FrameLayout viewport,field;private final HudFace[] tiles=new HudFace[6];private SeekBar size,alpha;private TextView label;
    LiveHud(StatsActivity h,FrameLayout root){host=h;this.root=root;}
    String status(){if(trial!=null)return "Controls: testing, not saved";
        return host.getSharedPreferences(PlayerPanel.STORE,0).contains(STORE_KEY)?"Controls: saved for gameplay":"Controls: installed layout";}
    boolean open(){return page!=null;}
    void atTitle(){inRoom=false;for(boolean[] changed:new boolean[][]{positioned,scaled,faded})java.util.Arrays.fill(changed,false);}
    void atCanvas(int pad){inRoom=true;Pad[] layout=trial==null?saved():trial;
        if(pad>=0)applyOne(pad,layout[pad]);else for(int i:new int[]{1,3,4,5})applyOne(i,layout[i]);}
    private Pad[] saved(){return decode(host.getSharedPreferences(PlayerPanel.STORE,0).getString(STORE_KEY,host.hudSeed()));}
    private static Pad[] decode(String text){
        Pad[] p=new Pad[6];JSONArray rows=null;try{if(text!=null&&!text.isEmpty())rows=new JSONArray(text);}catch(JSONException ignored){}
        for(int i=0;i<6;i++){Pad v=p[i]=new Pad();v.x=STOCK[i][0];v.y=STOCK[i][1];v.size=v.alpha=100;
            if(rows!=null)try{JSONArray r=rows.getJSONArray(i);double x=r.getDouble(0),y=r.getDouble(1);int s=r.getInt(2),a=r.getInt(3);if(x>=0&&x<=1&&y>=0&&y<=1&&s>=50&&s<=200&&a>=0&&a<=100){v.x=(float)x;v.y=(float)y;v.size=step(s);v.alpha=step(a);v.moved=r.getBoolean(4);}}catch(JSONException ignored){}
        }return p;
    }
    private static String encode(Pad[] pads){JSONArray a=new JSONArray();try{for(Pad p:pads)a.put(new JSONArray().put((double)p.x).put((double)p.y).put(p.size).put(p.alpha).put(p.moved));}catch(JSONException invalid){throw new IllegalStateException(invalid);}return a.toString();}
    private static int step(int n){return Math.round(n/5f)*5;}
    private void send(int i,String axis,String value){String target="1989 "+KEYS[i]+" "+axis;host.unity(target,"SetTextWithoutNotify","_");host.unity(target,"set_text",value);}
    private void applyOne(int i,Pad v){
        if(v.moved){send(i,"x","x"+Math.round(v.x*256));send(i,"y","y"+Math.round((1-v.y)*256));send(i,"z","align");}
        else if(positioned[i]){send(i,"x","x128");send(i,"y","y128");send(i,"z","authored");}
        // Don't start an animation on untouched stock appearance. In particular
        // an identity stick must remain the game's own visible, sized touch disk.
        if(v.size!=100||scaled[i])send(i,"s","s"+step(v.size));
        if(v.alpha!=100||faded[i])send(i,"a","a"+step(v.alpha));
        positioned[i]=v.moved;scaled[i]=v.size!=100;faded[i]=v.alpha!=100;
    }
    private void apply(Pad[] p){if(inRoom)for(int i=0;i<p.length;i++)applyOne(i,p[i]);}
    private int dp(int n){return host.panelDp(n);}
    private Button button(LinearLayout bar,String name,Runnable fn){Button b=new Button(host);b.setAllCaps(false);b.setTextSize(14);b.setText(name);b.setMinimumHeight(0);b.setMinHeight(0);b.setPadding(dp(8),0,dp(8),0);b.setOnClickListener(v->fn.run());bar.addView(b,new LinearLayout.LayoutParams(0,-1,1));return b;}
    private static float clamp(float x,float a,float b){return Math.max(a,Math.min(x,b));}
    /** Size the tiles in Android's measure pass. Changing LayoutParams from an
     * onLayout callback could leave six full-field ImageViews until the next edit. */
    private final class Board extends FrameLayout {
        Board(){super(host);}
        @Override protected void onMeasure(int ws,int hs){
            int mw=MeasureSpec.getSize(ws),mh=MeasureSpec.getSize(hs);int rw=Math.max(1,root.getWidth()),rh=Math.max(1,root.getHeight());
            float fit=Math.min(mw/(float)rw,mh/(float)rh);int w=Math.round(rw*fit),h=Math.round(rh*fit);setMeasuredDimension(w,h);
            for(int i=0;i<tiles.length;i++){
                HudFace tile=tiles[i];if(tile==null||tile.getParent()!=this)continue;
                float k=h*draft[i].size/100f;int tw=Math.max(1,Math.round(k*STOCK[i][2])),th=Math.max(1,Math.round(k*STOCK[i][3]));
                tile.measure(MeasureSpec.makeMeasureSpec(tw,MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(th,MeasureSpec.EXACTLY));
            }
        }
        @Override protected void onLayout(boolean changed,int l,int t,int r,int b){
            for(int i=0;i<tiles.length;i++){
                HudFace tile=tiles[i];if(tile==null||tile.getParent()!=this)continue;
                int w=tile.getMeasuredWidth(),h=tile.getMeasuredHeight();int x=Math.round(getWidth()*draft[i].x-w*.5f),y=Math.round(getHeight()*draft[i].y-h*.5f);
                tile.layout(x,y,x+w,y+h);
            }
        }
    }
    void edit(boolean pause){
        if(open())return;fromPause=pause;
        // The Pause entry is itself dispatched by the active gameplay scene.
        if(pause)inRoom=true;
        draft=trial==null?saved():decode(encode(trial));
        page=new LinearLayout(host);page.setOrientation(1);page.setClickable(true);page.setBackgroundColor(0xfffaf8f3);root.addView(page,-1,-1);
        viewport=new FrameLayout(host);page.addView(viewport,new LinearLayout.LayoutParams(-1,0,1));field=new Board();field.setBackgroundColor(0xff20242a);field.setClipChildren(true);field.setContentDescription("HUD play area");viewport.addView(field,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));
        for(int i=0;i<6;i++){final int id=i;if(images[i]==null)try(InputStream in=host.getAssets().open("1989-ui/pad-"+KEYS[i]+".png")){images[i]=BitmapFactory.decodeStream(in);}catch(java.io.IOException ignored){}
            HudFace tile=tiles[i]=new HudFace(host,images[i]);tile.setContentDescription(NAMES[i]+" control");tile.setFocusable(true);field.addView(tile);tile.setOnClickListener(v->{selected=id;refresh();});
            tile.setOnTouchListener(new View.OnTouchListener(){float gripX,gripY,downX,downY;int pointer=-1;
                @Override public boolean onTouch(View view,MotionEvent e){int action=e.getActionMasked();if(action==MotionEvent.ACTION_DOWN){pointer=e.getPointerId(0);downX=e.getRawX();downY=e.getRawY();gripX=downX-view.getX();gripY=downY-view.getY();selected=id;refresh();return true;}
                    if(pointer<0||pointer!=e.getPointerId(0))return false;if(action==MotionEvent.ACTION_CANCEL){pointer=-1;return true;}
                    if(action==MotionEvent.ACTION_MOVE||action==MotionEvent.ACTION_UP){if(e.getRawX()!=downX||e.getRawY()!=downY){
                        float w=field.getWidth(),h=field.getHeight(),rw=view.getWidth()/2f,rh=view.getHeight()/2f;Pad p=draft[id];p.x=clamp(e.getRawX()-gripX+rw,rw,w-rw)/w;p.y=clamp(e.getRawY()-gripY+rh,rh,h-rh)/h;p.moved=true;field.requestLayout();}
                        if(action==MotionEvent.ACTION_UP){pointer=-1;view.performClick();}return true;}return true;}});
        }
        label=new TextView(host);label.setTextColor(0xff28231e);label.setGravity(Gravity.CENTER);label.setTextSize(15);page.addView(label,-1,dp(28));label.setContentDescription("Select control");
        // Even overlapping or completely transparent controls can be selected.
        label.setOnClickListener(v->{PopupMenu menu=new PopupMenu(host,label);for(int i=0;i<6;++i)menu.getMenu().add(0,i,i,NAMES[i]);menu.setOnMenuItemClickListener(item->{selected=item.getItemId();tiles[selected].bringToFront();refresh();return true;});menu.show();});
        LinearLayout sliders=new LinearLayout(host);sliders.setGravity(Gravity.CENTER_VERTICAL);page.addView(sliders,-1,dp(32));size=slider(sliders,"Scale",30,true);alpha=slider(sliders,"Opacity",20,false);
        LinearLayout bar=new LinearLayout(host);page.addView(bar,-1,dp(40));button(bar,"Discard",this::cancel);button(bar,"Apply to all",()->{for(Pad p:draft){p.size=draft[selected].size;p.alpha=draft[selected].alpha;}refresh();});
        button(bar,"Test in game",()->{
            trial=decode(encode(draft));boolean paused=fromPause;closeEditor(false);apply(trial);
            if(!paused)host.toast("Start a run to test. Open Pause → Controls Positioning to Save or Discard.");
        });
        button(bar,"Save",()->{String value=encode(draft);if(!host.getSharedPreferences(PlayerPanel.STORE,0).edit().putString(STORE_KEY,value).commit()){host.toast("Layout was not saved.");return;}trial=null;apply(draft);dismiss();host.toast("Saved in this game.");});
        refresh();
    }
    private SeekBar slider(LinearLayout bar,String name,int max,boolean scaling){TextView t=new TextView(host);t.setTextColor(0xff28231e);t.setText("  "+name);bar.addView(t);SeekBar s=new SeekBar(host);s.setMax(max);bar.addView(s,new LinearLayout.LayoutParams(0,-1,1));s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar v){}public void onStopTrackingTouch(SeekBar v){}public void onProgressChanged(SeekBar v,int n,boolean user){if(user&&!sync){if(scaling)draft[selected].size=50+n*5;else draft[selected].alpha=n*5;refresh();}}});return s;}
    private void refresh(){Pad p=draft[selected];sync=true;size.setProgress(Math.round((p.size-50)/5f));alpha.setProgress(Math.round(p.alpha/5f));size.setContentDescription("Scale: "+p.size+"%");alpha.setContentDescription("Opacity: "+p.alpha+"%");sync=false;
        label.setText(NAMES[selected]+" ▾  ·  Scale "+p.size+"%   Opacity "+p.alpha+"%"+(trial==null?"":"  ·  Not saved"));place();}
    private void place(){if(!open())return;for(int i=0;i<tiles.length;i++){
        Pad p=draft[i];HudFace v=tiles[i];v.opacity(Math.round(255*p.alpha/100f));GradientDrawable edge=new GradientDrawable();edge.setColor(0);
        if(i==selected||p.alpha<15)edge.setStroke(dp(1),i==selected?Color.WHITE:Color.GRAY);v.setBackground(edge);
    }field.requestLayout();}
    private void closeEditor(boolean returnToSettings){if(open()){root.removeView(page);page=null;host.leaveHud(returnToSettings);}}
    void dismiss(){closeEditor(!fromPause);}
    boolean cancel(){if(!open())return false;boolean tested=trial!=null;trial=null;if(tested)apply(saved());dismiss();return true;}
}
