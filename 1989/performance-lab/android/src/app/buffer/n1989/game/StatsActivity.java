package app.buffer.n1989.game;

import android.graphics.Color;
import android.graphics.SurfaceTexture;
import android.os.Bundle;
import android.opengl.EGL14;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES20;
import android.util.Log;
import android.view.WindowManager;
import android.view.Gravity;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.TextView;
import com.unity3d.player.UnityPlayerActivity;
import java.lang.reflect.Method;
import java.util.Locale;

/** Host-owned activity for this *one* Unity release. No code, class, format string or method name comes from a mod.
 * Unity supplies the image buffers through its public Android external-display API. Unlike Choreographer or
 * Window.FrameMetrics, the texture callback observes the game's own output, not the activity or the display refresh rate.
 */
public final class StatsActivity extends UnityPlayerActivity implements TextureView.SurfaceTextureListener {
    private GameSession game;
    private PlayerPanel panel;
    boolean quickTouch;
    RendererChoice graphics;
    private long displayedFps; private double displayedMs;
    // Unity dispatches Application.OpenURL through the host Activity. Only our two
    // exact, argument-free actions stay inside the game. No mod-supplied callbacks.
    // The title action originates in Unity. On the diagnostic emulator only, ask
    // EGL about the context *already current on that calling thread*, before doing
    // any Android UI work. Never create/make-current a context just to get GL_VERSION;
    // that would only measure our own test. The host does not retain or alter it.
    private void observeGameDrawContext(){

        if(android.os.Looper.myLooper()==android.os.Looper.getMainLooper()){
            Log.d("RotoGraphics","Title action arrived on Android UI thread; not measuring HWUI");return;
        }
        EGLContext context=EGL14.eglGetCurrentContext();EGLDisplay display=EGL14.eglGetCurrentDisplay();
        EGLSurface draw=EGL14.eglGetCurrentSurface(EGL14.EGL_DRAW);
        if(EGL14.EGL_NO_CONTEXT.equals(context)||EGL14.EGL_NO_DISPLAY.equals(display)||EGL14.EGL_NO_SURFACE.equals(draw)){
            Log.d("RotoGraphics","No current game draw surface on the title action thread");return;
        }
        int[] val=new int[3];
        if(EGL14.eglQueryContext(display,context,EGL14.EGL_CONTEXT_CLIENT_VERSION,val,0) &&
           EGL14.eglQuerySurface(display,draw,EGL14.EGL_WIDTH,val,1) && EGL14.eglQuerySurface(display,draw,EGL14.EGL_HEIGHT,val,2)){
            String version=GLES20.glGetString(GLES20.GL_VERSION);
            if(version!=null && val[1]>1 && val[2]>1){graphics.observation=version;
                if(Log.isLoggable("RotoGraphics",Log.DEBUG))Log.i("RotoGraphics","Current draw: client="+val[0]+" surface="+val[1]+"x"+val[2]+" GL_VERSION="+version);}
        }
    }
    private boolean gamePage(android.content.Intent i){
        if(panel==null || i==null || !android.content.Intent.ACTION_VIEW.equals(i.getAction()))return false;
        String u=i.getDataString();boolean mods="roto1989-game://settings/mods".equals(u);
        boolean page="roto1989-game://settings/visuals".equals(u);
        if(!page && !mods && !"roto1989-game://settings/render".equals(u))return false;
        if(graphics.observation==null)observeGameDrawContext();
        runOnUiThread(()->{if(!isFinishing() && !isDestroyed()){graphics.rendered();if(page)rendererCaption();else if(mods)panel.mods();else panel.renderer();}});return true;
    }
    @Override public void startActivity(android.content.Intent i){if(!gamePage(i))super.startActivity(i);}
    @Override public void startActivity(android.content.Intent i,Bundle options){if(!gamePage(i))super.startActivity(i,options);}
    void managerPage(String page){
        if(!page.equals("textures")&&!page.equals("controls"))return;
        android.net.Uri u=new android.net.Uri.Builder().scheme("roto1989").authority(game.manager).path("/"+page).appendQueryParameter("profile",game.profile).build();
        try{startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW,u).setPackage(game.manager));}catch(android.content.ActivityNotFoundException e){android.widget.Toast.makeText(this,"The player is unavailable.",0).show();}
    }
    private static final int PICK=19891;
    private String trackKey, draftSection;

    void draft(String section,String operation,String key,boolean on,android.net.Uri file){
        if(draftSection!=null)return;
        draftSection=section;final Object ticket=panel.pageToken();
        new Thread(()->{
            android.os.Bundle answer=null;String error=null;
            try(android.os.ParcelFileDescriptor fd=file==null?null:getContentResolver().openFileDescriptor(file,"r")){
                Bundle request=new Bundle();request.putString("control",key);request.putBoolean("on",on);if(fd!=null)request.putParcelable("file",fd);
                answer=getContentResolver().call(android.net.Uri.parse("content://"+game.manager+".game-drafts"),operation,section,request);
                if(answer==null||!section.equals(answer.getString("section")))throw new IllegalStateException("No response from the player");
            }catch(Exception e){error=e.getLocalizedMessage();Log.w("RotoGameSettings","Draft provider: "+operation+" / "+section+" ("+e.getClass().getSimpleName()+")");}
            final Bundle result=answer;final String why=error;
            runOnUiThread(()->{draftSection=null;if(isDestroyed()||isFinishing()||ticket!=panel.pageToken())return;
                if(result!=null && section.equals(result.getString("section")))panel.draftPage(new android.content.Intent().putExtras(result));
                else if("CHOOSE_TRACK".equals(operation))panel.songError();else panel.message(why==null?"Settings unchanged.":why);
            });
        },"1989 game setting").start();
    }
    void chooseTrack(String key){if(draftSection!=null){panel.message("Finishing the previous change.");return;}trackKey=key;try{startActivityForResult(new android.content.Intent(android.content.Intent.ACTION_OPEN_DOCUMENT).addCategory(android.content.Intent.CATEGORY_OPENABLE).setType("*/*"),PICK);}catch(android.content.ActivityNotFoundException e){trackKey=null;panel.message("Files is unavailable.");}}
    @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putString("1989.track",trackKey);}
    @Override protected void onActivityResult(int code,int result,android.content.Intent data){
        if(code==PICK){String key=trackKey;trackKey=null;if(result==RESULT_OK && key!=null && data!=null && data.getData()!=null && "content".equals(data.getData().getScheme()))draft("music","CHOOSE_TRACK",key,true,data.getData());else {panel.message("Cancelled. Previous track kept.");draft("music","READ_DRAFT",null,false,null);}return;}
        super.onActivityResult(code,result,data);
    }
    void clickSound(){try{Class.forName("com.unity3d.player.UnityPlayer").getMethod("UnitySendMessage",String.class,String.class,String.class).invoke(null,"GameManager","OnClickSound","");}catch(ReflectiveOperationException ignored){}}
    void rendererCaption(){try{Class.forName("com.unity3d.player.UnityPlayer").getMethod("UnitySendMessage",String.class,String.class,String.class).invoke(null,"1989 Renderer caption","set_text","Rendering API: "+graphics.selected());}catch(ReflectiveOperationException ignored){}}
    @Override protected String updateUnityCommandLineArguments(String args){String line=graphics.launch(args);if(line!=null && line.contains("-force-gles30"))Log.i("RotoGraphics","Requesting -force-gles30 on Unity startup");return line;}
    @Override public void onBackPressed(){if(panel==null || !panel.back())super.onBackPressed();}

    private Object player;
    private Method displayChanged;
    private TextureView texture;
    private TextView meter;
    private DeviceHeat heat;
    private StartupScreen start;
    private Surface output;
    private boolean connected, foreground;
    private long first, last;
    private int intervals;
    private boolean seenBuffer;
    // Explicit adb log-tag opt-in on a test device. No frame records on ordinary
    // installs, no network or file logging. Batch producer timestamps to avoid logging per frame.
    private final boolean traceFrames=Log.isLoggable("RotoBench",Log.DEBUG);
    private final StringBuilder stamps=traceFrames?new StringBuilder(1400):null;
    private long batchStart;
    private void trace(long stamp){
        if(!traceFrames)return;
        if(stamps.length()==0)batchStart=stamp;
        stamps.append(stamp).append(' ');
        if(stamp-batchStart>=500_000_000L || stamps.length()>1300){Log.d("RotoBench",stamps.toString());stamps.setLength(0);}
    }
    private static View findPlayer(View node) {
        if (node.getClass().getName().equals("com.unity3d.player.UnityPlayer")) return node;
        if (node instanceof ViewGroup) {
            ViewGroup g=(ViewGroup)node;
            for (int i=0;i<g.getChildCount();i++) {View found=findPlayer(g.getChildAt(i)); if(found!=null)return found;}
        }
        return null;
    }
    // Ask Android to deliver this touchscreen gesture without waiting for its next
    // input batch. Do not consume/replay events or start a high-frequency polling loop.
    @Override public boolean dispatchTouchEvent(android.view.MotionEvent event) {
        int action=event.getActionMasked();
        if (quickTouch && (action==android.view.MotionEvent.ACTION_DOWN || action==android.view.MotionEvent.ACTION_POINTER_DOWN)
                && event.isFromSource(android.view.InputDevice.SOURCE_TOUCHSCREEN)) {
            getWindow().getDecorView().requestUnbufferedDispatch(event);
        }
        return super.dispatchTouchEvent(event);
    }
    @Override protected void onCreate(Bundle state) {
        // Games with a SurfaceView can render fine inside a software-composited Activity.
        // TextureView cannot: no available/updated callbacks are delivered in that case.
        // Request HWUI before the base activity installs its content, for this opt-in window only.
        game=new GameSession(this);panel=new PlayerPanel(this,game);graphics=new RendererChoice(panel.prefs);quickTouch=panel.prefs.getBoolean("quickTouch",true);
        if(game.needsImage)getWindow().addFlags(WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED);
        if(state!=null){trackKey=state.getString("1989.track");}
        super.onCreate(state);
        FrameLayout content=findViewById(android.R.id.content);
        // A held stick and a second finger on crouch must stay in the same Unity
        // MotionEvent stream. An optional Android view mustn't split off pointer 2.
        // No synthetic taps, sleeps or touch-to-mouse conversion.
        if(game.better)content.setMotionEventSplittingEnabled(false);
        if(!game.needsImage){attachMenu(content);if(state==null)start=new StartupScreen(content,null,graphics::rendered);return;}
        meter=new TextView(this);meter.setTextColor(Color.WHITE);meter.setBackgroundColor(0xff141414);meter.setAlpha(0.5f);
        meter.setTextSize(10);meter.setIncludeFontPadding(false);meter.setTypeface(android.graphics.Typeface.MONOSPACE);int pad=Math.round(3*getResources().getDisplayMetrics().density);
        meter.setPadding(pad,pad/2,pad,pad/2);meter.setClickable(false);meter.setFocusable(false);meter.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);reset();
        FrameLayout.LayoutParams pos=new FrameLayout.LayoutParams(-2,-2,Gravity.BOTTOM|Gravity.LEFT);// Preserve the horizontal inset; lift by two physical pixels, independent of density.
        pos.setMargins(pad*2+2,pad*2,pad*2,pad*2+2);
        try {
            player=findPlayer(content);if(player==null)throw new IllegalStateException();
            displayChanged=player.getClass().getMethod("displayChanged",int.class,Surface.class);
            texture=new TextureView(this);texture.setClickable(false);texture.setFocusable(false);texture.setOpaque(true);
            texture.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);texture.setSurfaceTextureListener(this);
            setSaturation(game.saturation!=1f?panel.prefs.getFloat("saturation",game.saturation):game.saturation);
            content.addView(texture,new FrameLayout.LayoutParams(-1,-1));
            texture.post(()->Log.i("RotoFrameStats", "Texture attached; HWUI="+texture.isHardwareAccelerated()));
        } catch (ReflectiveOperationException|RuntimeException unavailable) { Log.w("RotoFrameStats", "Display adapter unavailable");meter.setText("Frame stats unavailable"); }
        meter.setVisibility(game.meter?View.VISIBLE:View.GONE);content.addView(meter,pos);
        heat=new DeviceHeat(this, content, pad);refreshMeter();
        attachMenu(content);
        if(state==null)start=new StartupScreen(content,texture,graphics::rendered);
    }
    @Override protected void onDestroy(){if(start!=null)start.finish();if(panel!=null)panel.close();super.onDestroy();}
    void setSaturation(float amount){
        if(texture==null)return;
        if (amount==1f) { texture.setLayerPaint(new android.graphics.Paint()); return; }
        android.graphics.ColorMatrix matrix=new android.graphics.ColorMatrix();matrix.setSaturation(amount);
        android.graphics.Paint paint=new android.graphics.Paint();paint.setColorFilter(new android.graphics.ColorMatrixColorFilter(matrix));texture.setLayerPaint(paint);
    }
    private void attachMenu(FrameLayout content){
        if(game.menu==null)return;
        RewardMenu.attach(content,game,button->{
            switch(button.optString("action")){
                case "setSaturation": if(texture!=null)setSaturation((float)button.optDouble("value"));break;
                case "toggleStats": if(meter!=null){reset();meter.setVisibility(meter.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE);watchHeat();}break;
                case "addGold":int n=button.optInt("value");boolean saved=game.awardGold(n);
                    android.widget.Toast.makeText(this,saved?"Added "+n+" gold":"Gold was not changed",android.widget.Toast.LENGTH_SHORT).show();break;
            }
        },this::clickSound);
    }
    private boolean route(Surface to) {
        try {return !Boolean.FALSE.equals(displayChanged.invoke(player,0,to));}
        catch (ReflectiveOperationException|RuntimeException unavailable) {return false;}
    }
    void refreshMeter(){if(meter==null)return;FrameLayout.LayoutParams p=(FrameLayout.LayoutParams)meter.getLayoutParams();if(p!=null){int n=panel.prefs.getInt("corner",0);p.gravity=(n<2?Gravity.BOTTOM:Gravity.TOP)|((n&1)==0?Gravity.LEFT:Gravity.RIGHT);meter.setLayoutParams(p);}meter.setTextColor(panel.color());drawMeter();watchHeat();}
    private boolean readingMenu;
    void readingMenu(boolean on){readingMenu=on;if(meter!=null){meter.setImportantForAccessibility(on?View.IMPORTANT_FOR_ACCESSIBILITY_NO:View.IMPORTANT_FOR_ACCESSIBILITY_YES);if(!on)drawMeter();}}
    private void drawMeter(){if(meter==null||readingMenu)return;boolean fps=panel.prefs.getBoolean("fps",true),ms=panel.prefs.getBoolean("ms",true);meter.setText((fps?(displayedFps==0?"—":String.valueOf(displayedFps))+" FPS":"")+(fps&&ms?" · ":"")+(ms?(displayedFps==0?"—":String.format(Locale.ROOT,"%.1f",displayedMs))+" ms":""));meter.setAlpha(fps||ms?.5f:0f);}
    private void reset(){if(traceFrames)stamps.setLength(0);first=last=displayedFps=0;intervals=0;drawMeter();}
    private void watchHeat(){if(heat!=null){heat.configure(panel.prefs.getBoolean("battery",true),panel.prefs.getBoolean("thermal",true),panel.color(),panel.prefs.getInt("corner",0),panel.prefs.contains("corner")?panel.dp(5)+(meter.getAlpha()>0?meter.getLineHeight()+panel.dp(5):0):-1);heat.show(foreground && meter.getVisibility()==View.VISIBLE);}}
    @Override protected void onResume(){super.onResume();foreground=true;reset();watchHeat();}
    @Override protected void onPause(){foreground=false;watchHeat();reset();super.onPause();}
    @Override public void onSurfaceTextureAvailable(SurfaceTexture s,int w,int h){
        s.setDefaultBufferSize(w,h);output=new Surface(s);connected=route(output);Log.i("RotoFrameStats", "Output "+w+"x"+h+"; routed="+connected);
        if(!connected){route(null);meter.setText("Frame stats unavailable");texture.post(()->texture.setVisibility(View.GONE));}
    }
    @Override public void onSurfaceTextureSizeChanged(SurfaceTexture s,int w,int h){s.setDefaultBufferSize(w,h);reset();}
    @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture s){if(connected)route(null);connected=false;if(output!=null){output.release();output=null;}reset();return true;}
    @Override public void onSurfaceTextureUpdated(SurfaceTexture s){
        if(!connected||!foreground||meter.getVisibility()!=View.VISIBLE)return;
        long stamp=s.getTimestamp(); // producer's unscaled monotonic ns; redraws of our text never count
        if(!seenBuffer){Log.i("RotoFrameStats", "Received first game image; positive timestamp="+(stamp>0));seenBuffer=true;}
        if(stamp<=0||stamp==last)return;
        trace(stamp);
        if(last==0||stamp<last||stamp-last>3_000_000_000L){first=last=stamp;intervals=0;return;}
        last=stamp;intervals++;
        if(stamp-first<700_000_000L)return;
        double ms=(stamp-first)/(1_000_000.0*intervals);
        displayedFps=Math.round(1000.0/ms);displayedMs=ms;drawMeter();first=stamp;intervals=0;
    }
}
