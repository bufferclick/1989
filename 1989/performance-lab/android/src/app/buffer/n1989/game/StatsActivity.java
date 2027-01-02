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
import android.view.SurfaceHolder;
import android.view.SurfaceView;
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
    private final GameFrames gameFrames=new GameFrames();private NativeColour nativeColour;private android.graphics.Paint colourPaint;private boolean optionsReady;private final FrameRouteHealth routeHealth=new FrameRouteHealth();private final ProducerWindow nativeWindow=new ProducerWindow();private static final String OPTIONS="roto1989-game://runtime/options-ready";
    private GameSession game;
    PlayerPanel panel;private LiveHud hud;private GameplayTouches touches;private String covered;
    int panelDp(int n){return panel.dp(n);}void toast(String s){panel.message(s);}String hudSeed(){return game.layout;}
    void editHud(boolean pause){if(hud!=null){if(pause){covered=null;readingMenu(true);}hud.edit(pause);}}
    void leaveHud(boolean returnToSettings){if(!returnToSettings)readingMenu(false);}
    void unity(String object,String method,String value){try{if(sendMessage==null)sendMessage=Class.forName("com.unity3d.player.UnityPlayer").getMethod("UnitySendMessage",String.class,String.class,String.class);sendMessage.invoke(null,object,method,value);}catch(ReflectiveOperationException unavailable){Log.w("RotoControls","Unity message unavailable");}}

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
        String u=i.getDataString();
        if(game.needsImage && u!=null && u.startsWith("roto1989-game://") && !connected)gameFrames.capture();
        if(OPTIONS.equals(u)){mainQueue.post(()->{optionsReady=true;panel.titleAvailable();if(game.rooms)restoreSpawns();if(game.needsImage && !connected){displayUnavailable=false;scheduleDisplay();}});return true;}
        // Always leave the Unity callback before touching its display or
        // changing the view hierarchy, even if delivered on Android's UI thread.
        if("roto1989-game://runtime/title-listening".equals(u)){
            // Never route a display, reply or send a challenge on this stack.
            // The usual focused surface poll can now make its FIRST JNI call.
            mainQueue.post(()->{if(touches!=null)touches.room(false);if(start!=null)start.hide("scene");if(!isDestroyed() && nativeTitle.announce() && Log.isLoggable("RotoStartup",Log.DEBUG))Log.d("RotoStartup","Title listener running");});return true;
        }
        if("roto1989-game://runtime/native-title-located".equals(u)){
            mainQueue.post(()->nativeReply(NativeTitle.Query.LOCATE));return true;
        }
        if("roto1989-game://runtime/native-title-confirmed".equals(u)){
            mainQueue.post(()->nativeReply(NativeTitle.Query.CONFIRM));return true;
        }
        if("roto1989-game://runtime/title-output".equals(u)){
            mainQueue.post(()->{if(checkingOutput())titleOutput.replied();});return true;
        }
        if(u!=null&&u.startsWith("roto1989-game://runtime/touch/")){String key=u.substring(u.lastIndexOf('/')+1);mainQueue.post(()->{if(touches!=null)touches.reply(key);});return true;}
        if("roto1989-game://runtime/controls".equals(u)){mainQueue.post(()->{if(game.better)editHud(true);else pulse("1989 original positioning");});return true;}
        int pad="roto1989-game://runtime/hud-ready".equals(u)?-1:"roto1989-game://runtime/stick-ready".equals(u)?0:"roto1989-game://runtime/crouch-ready".equals(u)?2:-2;
        if(pad!=-2){mainQueue.post(()->{if(touches!=null)touches.canvas(pad);if(hud!=null)hud.atCanvas(pad);});return true;}
        boolean quiet="roto1989-game://runtime/audition-muted".equals(u);
        if(quiet || "roto1989-game://runtime/audition-restored".equals(u)){runOnUiThread(()->auditionGate.acknowledged(quiet));return true;}
        if(game.rooms && "roto1989-game://runtime/gss-ready".equals(u)){mainQueue.post(this::restoreSpawns);return true;}
        if(game.rooms && "roto1989-game://settings/gss".equals(u)){mainQueue.post(()->{covered="gss";panel.spawns();});return true;}
        boolean mods="roto1989-game://settings/mods".equals(u);
        boolean page="roto1989-game://settings/visuals".equals(u);
        if(!page && !mods && !"roto1989-game://settings/render".equals(u))return false;
        final long menuAction=mods && traceFrames?android.os.SystemClock.uptimeMillis():-1;
        if(graphics.observation==null)observeGameDrawContext();
        mainQueue.post(()->{if(!isFinishing() && !isDestroyed()){graphics.rendered();if(page)rendererCaption();else if(mods){if(hud!=null)hud.atTitle();covered="title";panel.openLibrary(menuAction);}else {covered="more";panel.renderer();}}});return true;
    }
    @Override public void startActivity(android.content.Intent i){if(!gamePage(i))super.startActivity(i);}
    @Override public void startActivity(android.content.Intent i,Bundle options){if(!gamePage(i))super.startActivity(i,options);}
    private void restoreSpawns(){for(String actor:PlayerPanel.ENEMIES)spawn(actor,panel.room(actor));}
    void spawn(String actor,int index){pulse("1989 "+actor+" room "+index);}
    void managerPage(String page){
        if(!page.equals("textures")&&!page.equals("controls"))return;
        android.net.Uri u=new android.net.Uri.Builder().scheme("roto1989").authority(game.manager).path("/"+page).appendQueryParameter("profile",game.profile).build();
        try{startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW,u).setPackage(game.manager));}catch(android.content.ActivityNotFoundException e){android.widget.Toast.makeText(this,"The player is unavailable.",0).show();}
    }
    private static final int PICK=19891;
    private String trackKey, previousSong, draftSection;
    private final TrackPreview audition=new TrackPreview();private int previewEpoch;private String launchedApi;
    private final boolean[] mutePulse=new boolean[2];
    private final AuditionMute auditionGate=new AuditionMute(this::sendMute,this::playWhenQuiet);
    private final android.os.Handler mainQueue=new android.os.Handler(android.os.Looper.getMainLooper());
    private android.os.ParcelFileDescriptor pendingAudio;private boolean comparingSongs;
    private final Runnable unavailable=()->{stopPreview();panel.message("Preview unavailable. Kept the track selection.");};
    private void sendMute(boolean on){int i=on?1:0;mutePulse[i]=!mutePulse[i];unity("1989 audition "+(on?"on":"off"),"set_text",mutePulse[i]?"a":"b");}
    private static void closeAudio(android.os.ParcelFileDescriptor file){if(file!=null)try{file.close();}catch(java.io.IOException ignored){}}
    private void cancelClip(){previewEpoch++;mainQueue.removeCallbacks(unavailable);audition.stop();closeAudio(pendingAudio);pendingAudio=null;}
    void compareSongs(boolean open){cancelClip();comparingSongs=open;if(open && foreground)auditionGate.start();else auditionGate.stop();}
    // Stop leaves the comparison page quiet. Back/Close or backgrounding the
    // activity restores Unity, without writing a single game volume preference.
    void stopPreview(){cancelClip();if(!comparingSongs || !foreground)auditionGate.stop();}
    private void playWhenQuiet(){
        if(!auditionGate.quiet() || pendingAudio==null)return;
        android.os.ParcelFileDescriptor file=pendingAudio;pendingAudio=null;mainQueue.removeCallbacks(unavailable);
        try{audition.play(file,unavailable,this::stopPreview);}catch(Exception e){unavailable.run();}
    }
    void preview(String key,boolean original){
        if(!comparingSongs || !foreground)return;cancelClip();int token=previewEpoch;
        mainQueue.removeCallbacks(unavailable);mainQueue.postDelayed(unavailable,20000);auditionGate.start();
        new Thread(()->{
            android.os.ParcelFileDescriptor fd=null;
            try{Bundle req=new Bundle();req.putString("control",key);req.putBoolean("on",original);
                Bundle b=getContentResolver().call(android.net.Uri.parse("content://"+game.manager+".game-drafts"),"PREVIEW","music",req);if(b!=null)fd=b.getParcelable("audio");
            }catch(Exception ignored){}
            final android.os.ParcelFileDescriptor file=fd;runOnUiThread(()->{
                if(token!=previewEpoch || isDestroyed() || isFinishing()){closeAudio(file);return;}
                if(file==null){unavailable.run();return;}pendingAudio=file;playWhenQuiet();
            });
        },"Song preview").start();
    }
    void reviewUpdate(){
        android.content.Intent i=getPackageManager().getLaunchIntentForPackage(game.manager);
        if(i==null){panel.message("The player is unavailable.");return;}
        startActivity(i.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK));
    }
    void applicationStatus(){
        StringBuilder live=new StringBuilder();
        if(game.meter && meter!=null && meter.getVisibility()==View.VISIBLE){
            String[] positions={"lower left","lower right","upper left","upper right"};
            live.append("Stats: ").append(positions[panel.prefs.getInt("corner",0)]).append(", FPS ").append(panel.prefs.getBoolean("fps",true)?"on":"off").append(", frame time ").append(panel.prefs.getBoolean("ms",true)?"on":"off");
        }
        if(game.saturation!=1f && texture!=null)line(live,"Saturation: "+panel.prefs.getFloat("saturation",game.saturation)+"×");
        line(live,"Touch delivery: "+(quickTouch?"immediate":"standard"));
        if(game.better)line(live,hud.status());
        if(graphics.observation!=null)line(live,"Renderer: "+graphics.observation);
        panel.showStatus("Live now · "+(live.length()==0?"No adjustable live overrides active":live.toString()));
        panel.showStatus("Next launch · "+(graphics.selected().equals(launchedApi)?"No renderer change pending":graphics.selected()+" requested; currently launched with "+launchedApi));
        draft("status","READ_DRAFT",null,false,null);
    }
    private static void line(StringBuilder list,String value){if(list.length()>0)list.append("\n");list.append(value);}

    void draft(String section,String operation,String key,boolean on,android.net.Uri file){
        if(draftSection!=null)return;
        draftSection=section;final Object ticket=panel.pageToken();final String kept=previousSong;
        new Thread(()->{
            android.os.Bundle answer=null;String error=null;
            try(android.os.ParcelFileDescriptor fd=file==null?null:getContentResolver().openFileDescriptor(file,"r")){
                Bundle request=new Bundle();request.putString("control",key);request.putBoolean("on",on);if("intro".equals(section)&&key!=null)request.putFloat("speed",Float.parseFloat(key));if(fd!=null){request.putParcelable("file",fd);try(android.database.Cursor cur=getContentResolver().query(file,new String[]{android.provider.OpenableColumns.DISPLAY_NAME},null,null,null)){if(cur!=null&&cur.moveToFirst())request.putString("name",cur.getString(0));}catch(RuntimeException unavailable){/* Display name is optional. */}}
                answer=getContentResolver().call(android.net.Uri.parse("content://"+game.manager+".game-drafts"),operation,section,request);
                if(answer==null||!section.equals(answer.getString("section")))throw new IllegalStateException("No response from the player");
            }catch(Exception e){error=e.getLocalizedMessage();Log.w("RotoGameSettings","Draft provider: "+operation+" / "+section+" ("+e.getClass().getSimpleName()+")");}
            final Bundle result=answer;final String why=error;
            runOnUiThread(()->{draftSection=null;if(isDestroyed()||isFinishing()||ticket!=panel.pageToken())return;
                if("status".equals(section)){java.util.ArrayList<String> changes=result==null?null:result.getStringArrayList("changes");panel.showStatus("Needs game update · "+(changes==null?"Player unavailable; pending changes unknown":changes.isEmpty()?"Nothing pending":android.text.TextUtils.join(", ",changes)+". Apply together with one game Update."));if(changes!=null && !changes.isEmpty())panel.offerGameUpdate();}
                else if(result!=null && section.equals(result.getString("section")))panel.draftPage(new android.content.Intent().putExtras(result));
                else if("CHOOSE_TRACK".equals(operation))panel.fileResult(key,"Could not use that file. Kept: "+kept);else panel.message(why==null?"Settings unchanged.":why);
            });
        },"1989 game setting").start();
    }
    void chooseTrack(String key){if(draftSection!=null){panel.message("Finishing the previous change.");return;}trackKey=key;previousSong=panel.kept(key);try{startActivityForResult(new android.content.Intent(android.content.Intent.ACTION_OPEN_DOCUMENT).addCategory(android.content.Intent.CATEGORY_OPENABLE).setType("*/*"),PICK);}catch(android.content.ActivityNotFoundException e){trackKey=null;panel.fileResult(key,"Files is unavailable. Kept: "+previousSong);previousSong=null;}}
    @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putString("1989.track",trackKey);if(trackKey!=null)b.putString("1989.previousSong",previousSong);b.putLong("1989.engine.process",android.os.Process.getStartElapsedRealtime());b.putBoolean("1989.title.seen",titleReady);}
    @Override protected void onActivityResult(int code,int result,android.content.Intent data){
        if(code==PICK){String key=trackKey;trackKey=null;if(key==null)return;if(result==RESULT_OK && data!=null && data.getData()!=null && "content".equals(data.getData().getScheme()))draft("music","CHOOSE_TRACK",key,true,data.getData());else panel.fileResult(key,"Cancelled. Kept: "+previousSong);previousSong=null;return;}
        super.onActivityResult(code,result,data);
    }
    void clickSound(){try{Class.forName("com.unity3d.player.UnityPlayer").getMethod("UnitySendMessage",String.class,String.class,String.class).invoke(null,"GameManager","OnClickSound","");}catch(ReflectiveOperationException ignored){}}
    void rendererCaption(){try{Class.forName("com.unity3d.player.UnityPlayer").getMethod("UnitySendMessage",String.class,String.class,String.class).invoke(null,"1989 Renderer caption","set_text","Rendering API: "+graphics.selected());}catch(ReflectiveOperationException ignored){}}
    @Override protected String updateUnityCommandLineArguments(String args){String line=graphics.launch(args);launchedApi=line!=null && line.contains("-force-gles30")?RendererChoice.GLES:RendererChoice.AUTO;if(line!=null && line.contains("-force-gles30"))Log.i("RotoGraphics","Requesting -force-gles30 on Unity startup");return line;}
    @Override public void onBackPressed(){if((hud==null || !hud.cancel()) && (panel==null || !panel.back()))super.onBackPressed();}

    private View player;
    private Method displayChanged, sendMessage;
    private TextureView texture;
    private TextView meter;
    private DeviceHeat heat;
    private StartupScreen start;
    // Presentation and the real Unity input/output handshake are independent.
    private boolean checkingTitle, captionAutoClosed;
    private final Runnable titleDeadline=this::titleExpired;
    private final Runnable pollTitle=new Runnable(){@Override public void run(){
        if(!checkingTitle)return;
        queryNativeTitle();
        if(checkingTitle)mainQueue.postDelayed(this,140);
    }};
    private final TitleOutput titleOutput=new TitleOutput();
    private final NativeTitle nativeTitle=new NativeTitle();
    private SurfaceView nativeView;private int surfaceGeneration;
    private boolean locatePulse,confirmPulse,firstTouch,traceFirstEnd;
    private final SurfaceHolder.Callback nativeChanges=new SurfaceHolder.Callback(){
        public void surfaceCreated(SurfaceHolder h){surfaceGeneration++;nativeTitle.lost();}
        public void surfaceChanged(SurfaceHolder h,int f,int w,int t){surfaceGeneration++;nativeTitle.lost();}
        public void surfaceDestroyed(SurfaceHolder h){nativeTitle.lost();}
    };
    private boolean titleReady, displayUnavailable, questionPulse;
    private final Runnable attachOutput=this::advanceDisplay;
    private final Runnable askOutput=()->{
        if(checkingOutput() && titleOutput.send()){
            questionPulse=!questionPulse;
            unity("1989 title output","set_text",questionPulse?"a":"b");
        }
    };
    private Surface output;private SurfaceTexture outputSource;
    private volatile boolean connected;private boolean foreground;
    private long first, last;
    private int intervals;
    private final Runnable missingTexture=()->{if(foreground && hasWindowFocus() && (output==null || !output.isValid() || !texture.isAvailable()) && !connected && !isDestroyed())nativeOnly();};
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
        if(node==null)return null;
        if (node.getClass().getName().equals("com.unity3d.player.UnityPlayer")) return node;
        if (node instanceof ViewGroup) {
            ViewGroup g=(ViewGroup)node;
            for (int i=0;i<g.getChildCount();i++) {View found=findPlayer(g.getChildAt(i)); if(found!=null)return found;}
        }
        return null;
    }
    boolean normalTouch(android.view.MotionEvent e){return super.dispatchTouchEvent(e);}
    // Ask Android to deliver this touchscreen gesture without waiting for its next
    // input batch. Do not consume/replay events or start a high-frequency polling loop.
    @Override public boolean dispatchTouchEvent(android.view.MotionEvent event) {
        int action=event.getActionMasked();
        boolean down=!firstTouch && action==android.view.MotionEvent.ACTION_DOWN && game!=null;
        boolean end=traceFirstEnd && (action==android.view.MotionEvent.ACTION_UP || action==android.view.MotionEvent.ACTION_CANCEL);
        if(down){
            if(start!=null)start.hide("touch"); // The same DOWN still goes to the game.
            firstTouch=true;traceFirstEnd=Log.isLoggable("RotoStartup",Log.DEBUG);
            if(traceFirstEnd && !game.needsImage)Log.d("RotoStartup","First native touch");
        }
        if (quickTouch && (action==android.view.MotionEvent.ACTION_DOWN || action==android.view.MotionEvent.ACTION_POINTER_DOWN)
                && event.isFromSource(android.view.InputDevice.SOURCE_TOUCHSCREEN)) {
            getWindow().getDecorView().requestUnbufferedDispatch(event);
        }
        // Observe only the first system gesture in an opted-in device check.
        // Android handling a gesture is not proof that Unity opened Options.
        boolean handled=touches!=null && !readingMenu && foreground ? touches.dispatch(event) : normalTouch(event);
        if(traceFirstEnd && (down || end)){
            String phase=down?"down":action==android.view.MotionEvent.ACTION_UP?"up":"cancel";
            Log.d("RotoStartup","First dispatch "+phase+" ready="+titleReady+" focused="+hasWindowFocus()+" playerFocus="+(player!=null && player.hasFocus())+" handled="+handled);
            if(end)traceFirstEnd=false;
        }
        return handled;
    }
    @Override protected void onCreate(Bundle state) {
        // Even a zero-mod or native-display game has an Android Mod Menu.
        // Compose its real views over the game in the same accelerated window;
        // this does NOT select a Unity graphics API or route an external display.
        game=new GameSession(this);panel=new PlayerPanel(this,game);graphics=new RendererChoice(panel.prefs);quickTouch=panel.prefs.getBoolean("quickTouch",true);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED);
        if(state!=null){trackKey=state.getString("1989.track");previousSong=state.getString("1989.previousSong","previous selection");}
        // Android can restore a Bundle into a newly created process. It is not
        // evidence that this Unity instance has ever rendered an interactive title.
        boolean loading=state==null || state.getLong("1989.engine.process",-1)!=android.os.Process.getStartElapsedRealtime() || !state.getBoolean("1989.title.seen");
        titleReady=!loading;
        super.onCreate(state);panel.prepareArt();if(titleReady)panel.titleAvailable();
        FrameLayout content=findViewById(android.R.id.content);
        // A held stick and a second finger on crouch must stay in the same Unity
        // MotionEvent stream. An optional Android view mustn't split off pointer 2.
        // No synthetic taps, sleeps or touch-to-mouse conversion.
        if(game.geometry!=null){content.setMotionEventSplittingEnabled(false);hud=new LiveHud(this,content,game.geometry,game.better);if(game.better||game.buttonDrag||game.dynamicStick)touches=new GameplayTouches(this,content,game,hud);}
        player=findPlayer(content);
        // A SurfaceView placed ABOVE its window also covers Android views that
        // are clickable and visible to accessibility. Choose its normal media
        // sublayer before attachment; never replace a live surface on menu taps.
        SurfaceView original=findSurface(player);
        if(original!=null && !original.isAttachedToWindow())original.setZOrderOnTop(false);
        if(!game.needsImage){attachMenu(content);if(loading)attachLoading(content);return;}
        meter=new TextView(this);meter.setTextColor(Color.WHITE);meter.setBackgroundColor(0xff141414);meter.setAlpha(0.5f);
        meter.setTextSize(10);meter.setIncludeFontPadding(false);meter.setTypeface(android.graphics.Typeface.MONOSPACE);int pad=Math.round(3*getResources().getDisplayMetrics().density);
        meter.setPadding(pad,pad/2,pad,pad/2);meter.setClickable(false);meter.setFocusable(false);meter.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);reset();
        FrameLayout.LayoutParams pos=new FrameLayout.LayoutParams(-2,-2,Gravity.BOTTOM|Gravity.LEFT);// Preserve the horizontal inset; lift by two physical pixels, independent of density.
        pos.setMargins(pad*2+2,pad*2,pad*2,pad*2+2);
        try {
            nativeColour=new NativeColour(this,mainQueue);content.addView(nativeColour,new FrameLayout.LayoutParams(-1,-1));
            texture=new TextureView(this);texture.setClickable(false);texture.setFocusable(false);texture.setOpaque(true);
            // The stock SurfaceView owns display 0 during Unity's startup. Do not
            // replace it just because Android allocated our optional TextureView.
            texture.setVisibility(View.INVISIBLE);
            texture.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);texture.setSurfaceTextureListener(this);
            setSaturation(game.saturation!=1f?panel.prefs.getFloat("saturation",game.saturation):game.saturation);
            content.addView(texture,new FrameLayout.LayoutParams(-1,-1));
            texture.post(()->Log.i("RotoFrameStats", "Texture attached; HWUI="+texture.isHardwareAccelerated()));
        } catch (RuntimeException unavailable) { Log.w("RotoFrameStats", "Display adapter unavailable");displayUnavailable=true; }
        meter.setVisibility(game.meter&&panel.prefs.getBoolean("stats.visible",true)?View.VISIBLE:View.GONE);content.addView(meter,pos);
        heat=new DeviceHeat(this, content, pad);refreshMeter();
        attachMenu(content);
        if(loading)attachLoading(content);
    }
    private void attachLoading(FrameLayout root){
        start=new StartupScreen(root,mainQueue,(reason,ms)->{
            captionAutoClosed=!"touch".equals(reason);
            startupEvent("Loading caption cleared "+reason+" "+ms);
        });
        startupEvent("Loading caption attached");
        checkingTitle=true;mainQueue.post(pollTitle);mainQueue.postDelayed(titleDeadline,30000);
    }
    private static SurfaceView findSurface(View v){
        if(v instanceof SurfaceView)return (SurfaceView)v;
        if(v instanceof ViewGroup){ViewGroup group=(ViewGroup)v;for(int i=0;i<group.getChildCount();i++){
            SurfaceView s=findSurface(group.getChildAt(i));if(s!=null)return s;
        }}return null;
    }
    SurfaceView gameSurface(){if(player==null)player=findPlayer(findViewById(android.R.id.content));return findSurface(player);}
    private final Runnable nativeSample=new Runnable(){public void run(){
        if(!foreground||connected||isDestroyed()||meter==null||meter.getVisibility()!=View.VISIBLE)return;
        long now=android.os.SystemClock.elapsedRealtimeNanos(),id=gameFrames.id();
        double ms=nativeWindow.sample(id,now);
        if(ms>0){displayedMs=ms;displayedFps=Math.round(1000./ms);drawMeter();}
        else if(displayedMs>0 && nativeWindow.stale(now)){displayedFps=0;displayedMs=0;drawMeter();}
        if(displayUnavailable && texture!=null && hasWindowFocus() && !readingMenu && routeHealth.mayRetry(android.os.SystemClock.uptimeMillis(),Double.isNaN(ms) && nativeWindow.stale(now),titleReady||optionsReady)){
            displayUnavailable=false;scheduleDisplay();
        }
        frameDiagnostic(id);mainQueue.postDelayed(this,800);
    }};
    private void fallback(){mainQueue.removeCallbacks(nativeSample);nativeWindow.reset();if(nativeColour!=null)nativeColour.use(foreground && displayUnavailable && !connected?colourPaint:null);
        if(foreground && !connected && game.needsImage && meter!=null && meter.getVisibility()==View.VISIBLE)mainQueue.post(nativeSample);}
    private final Runnable noOutput=new Runnable(){public void run(){if(!connected||!foreground||!hasWindowFocus()||isDestroyed())return;
        long left=routeHealth.remaining(android.os.SystemClock.uptimeMillis());
        if(left>0){mainQueue.postDelayed(this,left);return;}
        frameDiagnostic(-1);nativeOnly();
    }};
    private long lastProducer,lastReport;
    private void frameDiagnostic(long id){if(!Log.isLoggable("RotoFrameStats",Log.DEBUG))return;
        long now=android.os.SystemClock.uptimeMillis();if(now-lastReport<4000)return;lastReport=now;
        Log.d("RotoFrameStats","Meter source="+(connected?"texture":"native")+" next="+id+" lastTexture="+lastProducer+" confirmed="+(titleReady||optionsReady)+" focused="+hasWindowFocus()+" unavailable="+displayUnavailable);
    }
    private void forgetNative(){
        if(nativeView!=null)nativeView.getHolder().removeCallback(nativeChanges);
        nativeView=null;nativeTitle.lost();
    }
    private int nativeSurface(){
        if(!checkingTitle || !foreground || !hasWindowFocus() || isFinishing() || isDestroyed())return -1;
        if(nativeView==null || !nativeView.isAttachedToWindow()){
            forgetNative();if(player==null)player=findPlayer(findViewById(android.R.id.content));nativeView=findSurface(player);
            if(nativeView!=null){surfaceGeneration++;nativeView.getHolder().addCallback(nativeChanges);}
        }
        return nativeView!=null && nativeView.isShown() && nativeView.getWidth()>1 && nativeView.getHeight()>1 && nativeView.getHolder().getSurface().isValid()?surfaceGeneration:-1;
    }
    private void queryNativeTitle(){
        if(connected)return;
        switch(nativeTitle.poll(nativeSurface(),android.os.SystemClock.uptimeMillis())){
            case LOCATE:locatePulse=!locatePulse;unity("1989 native title locate","set_text",locatePulse?"a":"b");break;
            case CONFIRM:confirmPulse=!confirmPulse;unity("1989 native title confirm","set_text",confirmPulse?"a":"b");break;
            default:break;
        }
    }
    private void nativeReply(NativeTitle.Query reply){
        if(!nativeTitle.accept(reply,nativeSurface()))return;
        if(Log.isLoggable("RotoStartup",Log.DEBUG))Log.d("RotoStartup",reply==NativeTitle.Query.LOCATE?"Native title located":"Native title confirmed");
        if(reply!=NativeTitle.Query.CONFIRM)return;
        if(game.needsImage && !displayUnavailable)scheduleDisplay();
        else finishTitle();
    }
    private static void startupEvent(String event){
        if(Log.isLoggable("RotoStartup",Log.DEBUG))Log.d("RotoStartup",event);
    }
    private void stopTitleCheck(){
        checkingTitle=false;mainQueue.removeCallbacks(pollTitle);mainQueue.removeCallbacks(titleDeadline);forgetNative();
    }
    private void titleExpired(){
        startupEvent("Fail open without Play signal");stopTitleCheck();
        // Never leave a stale last buffer covering the native game after a
        // failed initial handoff. This is NOT a successful Stats launch.
        if(game.needsImage && !titleReady && !optionsReady)nativeOnly();
    }
    private void nativeOnly(){
        displayUnavailable=true;routeHealth.lost(android.os.SystemClock.uptimeMillis());
        if(connected)route(null);
        connected=false;titleOutput.lost();mainQueue.removeCallbacks(noOutput);
        if(texture!=null)texture.setVisibility(View.GONE);
        if(meter!=null)reset();fallback();
        Log.w("RotoFrameStats","Optional display unavailable; using the native game display");
    }
    private void finishTitle(){
        stopTitleCheck();graphics.rendered();titleReady=true;panel.titleAvailable();if(start!=null)start.hide("title");
        startupEvent("Play branch signalled");reportReady();
    }
    private void reportReady(){
        // Diagnostic only: both a confirmed game surface and an automatically
        // dismissed caption on THIS launch. Never controls the presentation.
        if(titleReady && captionAutoClosed)startupEvent("Play branch ready");
    }
    private boolean checkingOutput(){
        return connected && !titleReady && foreground && hasWindowFocus() && !isFinishing() && !isDestroyed();
    }
    private void scheduleDisplay(){
        if(game.needsImage){mainQueue.removeCallbacks(attachOutput);mainQueue.post(attachOutput);}
    }
    private void lostFocus(){
        nativeTitle.lost();mainQueue.removeCallbacks(askOutput);
        if(connected && !titleReady)titleOutput.begin(true);
    }
    private void advanceDisplay(){
        if(isFinishing() || isDestroyed() || connected || displayUnavailable || texture==null)return;
        // Recheck on the main queue, not inside an engine focus callback or
        // a TextureView draw. Confirm on a replaced native surface again.
        if(!TitleOutput.mayAttach(optionsReady || titleReady || nativeTitle.confirmed(nativeSurface()),foreground,hasWindowFocus()))return;
        if(texture.getVisibility()!=View.VISIBLE){texture.setVisibility(View.VISIBLE);texture.postOnAnimation(attachOutput);return;}
        if(output==null || !output.isValid() || !texture.isAvailable()){mainQueue.removeCallbacks(missingTexture);mainQueue.postDelayed(missingTexture,1800);return;}mainQueue.removeCallbacks(missingTexture);
        connected=route(output);
        Log.i("RotoFrameStats","Output "+texture.getWidth()+"x"+texture.getHeight()+"; routed="+connected);
        if(!connected){route(null);stopTitleCheck();nativeOnly();return;}
        if(!titleReady && Log.isLoggable("RotoStartup",Log.DEBUG))Log.d("RotoStartup","Native Play branch active");
        forgetNative();titleOutput.begin(!titleReady && !optionsReady);routeHealth.attached(android.os.SystemClock.uptimeMillis());mainQueue.removeCallbacks(noOutput);mainQueue.postDelayed(noOutput,FrameRouteHealth.STARTING);fallback();
    }
    @Override protected void onDestroy(){mainQueue.removeCallbacks(noOutput);mainQueue.removeCallbacks(missingTexture);mainQueue.removeCallbacks(nativeSample);gameFrames.lost();if(nativeColour!=null)nativeColour.use(null);stopTitleCheck();mainQueue.removeCallbacks(attachOutput);mainQueue.removeCallbacks(askOutput);if(start!=null)start.hide(null);if(panel!=null)panel.close();super.onDestroy();}
    void setSaturation(float amount){
        android.graphics.ColorMatrix matrix=new android.graphics.ColorMatrix();matrix.setSaturation(amount);
        colourPaint=amount==1f?null:new android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG);if(colourPaint!=null)colourPaint.setColorFilter(new android.graphics.ColorMatrixColorFilter(matrix));
        if(texture!=null){texture.setLayerPaint(colourPaint==null?new android.graphics.Paint():colourPaint);texture.invalidate();}
        if(nativeColour!=null)nativeColour.use(displayUnavailable && foreground?colourPaint:null);
    }
    private void attachMenu(FrameLayout content){
        if(game.menu==null)return;
        RewardMenu.attach(content,game,button->{
            switch(button.optString("action")){
                case "setSaturation": float amount=(float)button.optDouble("value");panel.prefs.edit().putFloat("saturation",amount).apply();setSaturation(amount);break;
                case "toggleStats": if(meter!=null){reset();meter.setVisibility(meter.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE);panel.prefs.edit().putBoolean("stats.visible",meter.getVisibility()==View.VISIBLE).apply();watchHeat();fallback();}break;
                case "addGold":int n=button.optInt("value");boolean saved=game.awardGold(n);
                    android.widget.Toast.makeText(this,saved?"Added "+n+" gold":"Gold was not changed",android.widget.Toast.LENGTH_SHORT).show();break;
            }
        },this::clickSound);
    }
    private boolean route(Surface to) {
        try {if(player==null)player=findPlayer(findViewById(android.R.id.content));if(player==null)return false;
            if(displayChanged==null)displayChanged=player.getClass().getMethod("displayChanged",int.class,Surface.class);return !Boolean.FALSE.equals(displayChanged.invoke(player,0,to));}
        catch (ReflectiveOperationException|RuntimeException unavailable) {return false;}
    }
    void refreshMeter(){if(meter==null)return;FrameLayout.LayoutParams p=(FrameLayout.LayoutParams)meter.getLayoutParams();if(p!=null){int n=panel.prefs.getInt("corner",0);p.gravity=(n<2?Gravity.BOTTOM:Gravity.TOP)|((n&1)==0?Gravity.LEFT:Gravity.RIGHT);meter.setLayoutParams(p);}meter.setTextColor(panel.color());drawMeter();watchHeat();}
    private boolean readingMenu;
    private void pulse(String object){unity(object,"SetTextWithoutNotify","_");unity(object,"set_text","a");}
    void readingMenu(boolean on){if(!on && readingMenu && covered!=null){String show="1989 "+covered+" show";covered=null;mainQueue.post(()->{if(!isDestroyed())pulse(show);});}if(on && touches!=null)touches.cancel();readingMenu=on;if(meter!=null){meter.setImportantForAccessibility(on?View.IMPORTANT_FOR_ACCESSIBILITY_NO:View.IMPORTANT_FOR_ACCESSIBILITY_YES);if(!on)drawMeter();}}
    private void drawMeter(){if(meter==null||readingMenu)return;boolean fps=panel.prefs.getBoolean("fps",true),ms=panel.prefs.getBoolean("ms",true);
        if(displayedMs<=0)meter.setText(fps||ms?"Waiting for game frames":"");else{
            String rate=displayedMs>1000?String.format(Locale.ROOT,"%.2f",1000./displayedMs):String.valueOf(displayedFps);
            meter.setText((fps?rate+" FPS":"")+(fps&&ms?" · ":"")+(ms?String.format(Locale.ROOT,"%.1f",displayedMs)+" ms":""));
        }meter.setAlpha(fps||ms?.5f:0f);}
    private void reset(){if(traceFrames)stamps.setLength(0);first=last=displayedFps=0;displayedMs=0;intervals=0;drawMeter();}
    private void watchHeat(){if(heat!=null){heat.configure(panel.prefs.getBoolean("battery",true),panel.prefs.getBoolean("thermal",true),panel.color(),panel.prefs.getInt("corner",0),panel.prefs.contains("corner")?panel.dp(5)+(meter.getAlpha()>0?meter.getLineHeight()+panel.dp(5):0):-1);heat.show(foreground && meter.getVisibility()==View.VISIBLE);}}
    @Override protected void onResume(){super.onResume();foreground=true;if(start!=null)start.resumed();if(comparingSongs)auditionGate.start();reset();watchHeat();fallback();if(optionsReady||titleReady){displayUnavailable=false;}scheduleDisplay();}
    @Override public void onWindowFocusChanged(boolean focused){super.onWindowFocusChanged(focused);if(focused){if(connected){routeHealth.focused(android.os.SystemClock.uptimeMillis());mainQueue.removeCallbacks(noOutput);mainQueue.postDelayed(noOutput,2000);}scheduleDisplay();}else lostFocus();}
    @Override protected void onPause(){foreground=false;mainQueue.removeCallbacks(noOutput);fallback();if(touches!=null)touches.cancel();lostFocus();stopPreview();watchHeat();reset();super.onPause();}
    @Override public void onSurfaceTextureAvailable(SurfaceTexture s,int w,int h){
        s.setDefaultBufferSize(w,h);outputSource=s;output=new Surface(s);lastProducer=-1;texture.setLayerPaint(colourPaint==null?new android.graphics.Paint():colourPaint);scheduleDisplay();
    }
    @Override public void onSurfaceTextureSizeChanged(SurfaceTexture s,int w,int h){s.setDefaultBufferSize(w,h);reset();if(connected && !titleReady){mainQueue.removeCallbacks(askOutput);titleOutput.begin(true);}}
    @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture s){if(outputSource!=s)return true;outputSource=null;mainQueue.removeCallbacks(askOutput);if(connected)route(null);connected=false;titleOutput.lost();if(output!=null){output.release();output=null;}mainQueue.removeCallbacks(noOutput);reset();fallback();return true;}
    @Override public void onSurfaceTextureUpdated(SurfaceTexture s){
        if(s!=outputSource || !connected || !foreground || isFinishing() || isDestroyed())return;
        // TextureView can also update after a resize or layer-paint change. A
        // redraw of its cached image is not another Unity frame. Without a
        // producer clock, let the watchdog return to the native producer counter.
        long stamp=s.getTimestamp();if(stamp<=0 || stamp==lastProducer)return;
        if(stamp<lastProducer)reset();lastProducer=stamp;routeHealth.image(android.os.SystemClock.uptimeMillis());
        if(!seenBuffer){Log.i("RotoFrameStats", "Received first game image; positive timestamp="+(stamp>0));seenBuffer=true;}
        if(!titleOutput.live() && hasWindowFocus()){
            switch(titleOutput.buffer(stamp)){
                case CHECK_SCENE:
                    mainQueue.removeCallbacks(askOutput);mainQueue.post(askOutput);break;
                case PRESENTED:
                    if(!titleReady && !optionsReady){
                        if(Log.isLoggable("RotoStartup",Log.DEBUG))Log.d("RotoStartup","Focused title output "+titleOutput.first+" "+titleOutput.asked+" "+titleOutput.last);
                        finishTitle();
                    }
                    break;
                default:break;
            }
        }
        if(meter.getVisibility()!=View.VISIBLE || stamp<=0 || stamp==last)return;
        trace(stamp);
        if(last==0||stamp<last){first=last=stamp;intervals=0;return;}
        last=stamp;intervals++;
        if(stamp-first<700_000_000L)return;
        double ms=(stamp-first)/(1_000_000.0*intervals);
        displayedFps=Math.round(1000.0/ms);displayedMs=ms;drawMeter();first=stamp;intervals=0;
    }
}
