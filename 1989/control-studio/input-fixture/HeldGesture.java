package app.buffer.n1989.inputcheck;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.graphics.Bitmap;
import android.os.Bundle;
import android.os.SystemClock;
import android.os.ParcelFileDescriptor;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.view.accessibility.AccessibilityWindowInfo;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.BufferedReader;
import java.io.InputStreamReader;

/** Fixed two-finger regression on the default 1440×720 gameplay HUD. Exercise public
 * OS input, not a Unity method or a preference write. Frame times here include capture
 * overhead; they are not touch latency. Never send input to an unexpected window. */
public final class HeldGesture extends Instrumentation {
    private static final String GAME="app.buffer.n1989.grannylegacy.modded";
    private UiAutomation ui;
    private long down;
    private int fingers;
    private float stickY=522;
    private boolean contacts;private final float[] xs={164,1010,164},ys={166,330,166};
    private final Bundle result=new Bundle();

    private Bundle controls;
    @Override public void onCreate(Bundle args){super.onCreate(args);controls=args;start();}
    private boolean focusedGame(){
        for(AccessibilityWindowInfo w:ui.getWindows())if(w.isFocused()){
            AccessibilityNodeInfo root=w.getRoot();
            if(root!=null && root.getPackageName()!=null)return GAME.contentEquals(root.getPackageName());
        }
        // Unity can expose a SurfaceView with no accessible root. Get the actual
        // focused window from WindowManager, not the last-resumed process or a PID.
        // executeShellCommand starts a program with arguments, not a shell pipeline.
        // Inspect the first focus record and fail closed if that isn't our activity.
        try(BufferedReader in=new BufferedReader(new InputStreamReader(new ParcelFileDescriptor.AutoCloseInputStream(
                ui.executeShellCommand("dumpsys window"))))){
            String line;
            while((line=in.readLine())!=null){
                if(line.trim().startsWith("mCurrentFocus="))return line.contains(" "+GAME+"/app.buffer.n1989.game.StatsActivity}");
            }
        }catch(IOException ignored){}
        return false;
    }
    private void requireGame(){if(!focusedGame())throw new IllegalStateException("Signed gameplay window is not focused");}
    private void event(int action,int count){
        requireGame();
        MotionEvent.PointerProperties[] ids=new MotionEvent.PointerProperties[count];
        MotionEvent.PointerCoords[] points=new MotionEvent.PointerCoords[count];
        for(int i=0;i<count;i++){
            ids[i]=new MotionEvent.PointerProperties();ids[i].id=i;ids[i].toolType=MotionEvent.TOOL_TYPE_FINGER;
            points[i]=new MotionEvent.PointerCoords();points[i].x=contacts?xs[i]:(i==0?210:164);points[i].y=contacts?ys[i]:(i==0?stickY:166);
            points[i].pressure=1;points[i].size=.09f;
        }
        MotionEvent e=MotionEvent.obtain(down,SystemClock.uptimeMillis(),action,count,ids,points,0,0,1,1,0,0,InputDevice.SOURCE_TOUCHSCREEN,0);
        try{if(!ui.injectInputEvent(e,true))throw new IllegalStateException("Gesture not delivered");}finally{e.recycle();}
        int kind=action & MotionEvent.ACTION_MASK;
        fingers=kind==MotionEvent.ACTION_UP||kind==MotionEvent.ACTION_CANCEL?0:kind==MotionEvent.ACTION_POINTER_UP?count-1:count;
    }
    private void aim(float to){float from=stickY;for(int i=1;i<=4;i++){stickY=from+(to-from)*i/4;event(MotionEvent.ACTION_MOVE,1);SystemClock.sleep(35);}}
    // Wait for a *visible* input response, not a guessed Unity frame interval.
    // During its animation the game briefly hides both figures. Never choose a
    // frame based on whether the room moved: motion is tested independently.
    private int postureArea(Bitmap frame){
        int w=93,h=164,area=0;int[] px=new int[w*h];frame.getPixels(px,0,w,118,80,w,h);
        for(int c:px){int r=c>>16&255,g=c>>8&255,b=c&255;if((299*r+587*g+114*b+500)/1000>219)area++;}
        return area;
    }
    private int stickCenter(Bitmap frame){return stickCenter(frame,210,522);}
    private int stickCenter(Bitmap frame,int x,int expectedY){
        // One vertical chord of the bright default stick. Python measures the
        // complete connected disk on each of the frames that we keep.
        final int top=Math.max(0,expectedY-157);int[] px=new int[Math.min(316,frame.getHeight()-top)];frame.getPixels(px,0,1,x,top,1,px.length);
        int start=0,center=-1;
        for(int i=0;i<=px.length;i++){
            if(i<px.length){int c=px[i],r=c>>16&255,g=c>>8&255,b=c&255;
                int min=Math.min(r,Math.min(g,b));if(min>=230 && Math.max(r,Math.max(g,b))-min<=12)continue;}
            int size=i-start;
            if(size>=130 && size<=174){if(center!=-1)return -1;center=top+(i-1+start)/2;}
            start=i+1;
        }
        return center;
    }
    private void awaitFrame(String name,int expectedArea,int expectedY)throws IOException {awaitFrame(name,expectedArea,expectedY,false);}
    private void awaitFrame(String name,int expectedArea,int expectedY,boolean alreadyWalking)throws IOException {
        long end=SystemClock.uptimeMillis()+8500;int area=-1,y=-1;
        do{
            requireGame();Bitmap frame=ui.takeScreenshot();if(frame==null)throw new IOException("No game frame");
            try{
                if(frame.getWidth()!=1440 || frame.getHeight()!=720)throw new IOException("Unexpected gameplay dimensions");
                if(frame.getConfig()==Bitmap.Config.HARDWARE){Bitmap copy=frame.copy(Bitmap.Config.ARGB_8888,false);frame.recycle();frame=copy;}
                area=postureArea(frame);y=stickCenter(frame);
                // While waiting for the independent posture animation, never
                // discard a frame showing a lost deflection and wait for recovery.
                if(alreadyWalking && Math.abs(y-expectedY)>6)throw new IOException(name+": lost held stick ("+y+", expected "+expectedY+")");
                if(Math.abs(area-expectedArea)<=expectedArea/12 && Math.abs(y-expectedY)<=6){
                    try(FileOutputStream f=new FileOutputStream(new File(getTargetContext().getFilesDir(),name+".png"))){
                        if(!frame.compress(Bitmap.CompressFormat.PNG,100,f))throw new IOException("Could not retain frame");
                    }
                    result.putLong(name,SystemClock.uptimeMillis());return;
                }
            }finally{frame.recycle();}
            SystemClock.sleep(180);
        }while(SystemClock.uptimeMillis()<end);
        throw new IOException(name+" did not settle; posture "+area+"/"+expectedArea+", stick "+y+"/"+expectedY);
    }
    private void shot(String name)throws IOException {
        SystemClock.sleep(440);requireGame();Bitmap b=ui.takeScreenshot();if(b==null)throw new IOException("No foreground frame");
        try(FileOutputStream f=new FileOutputStream(new File(getTargetContext().getFilesDir(),name+".png"))){
            if(b.getWidth()!=1440||b.getHeight()!=720||!b.compress(Bitmap.CompressFormat.PNG,100,f))throw new IOException("Different gameplay surface");
        }finally{b.recycle();}
    }
    private void begin(int x,int y){xs[0]=x;ys[0]=y;down=SystemClock.uptimeMillis();event(MotionEvent.ACTION_DOWN,1);}
    private void slide(int id,int dx,int dy){for(int i=0;i<8;i++){xs[id]+=dx/8f;ys[id]+=dy/8f;event(MotionEvent.ACTION_MOVE,fingers);SystemClock.sleep(32);}}
    // The unowned look gesture must span multiple Unity input frames on a slow
    // software renderer. Do not pick a frame based on measured camera motion.
    private void look(String label,int id,int dx)throws IOException {
        // Keep successive overlapping views. A real turn can carry a wall
        // feature completely out of the camera before the gesture ends.
        for(int step=1;step<=6;step++){
            for(int i=0;i<2;i++){xs[id]+=dx/12f;event(MotionEvent.ACTION_MOVE,fingers);SystemClock.sleep(85);}
            shot(label+step);
        }
    }
    private void released(String label)throws IOException {
        long end=SystemClock.uptimeMillis()+8500;do{requireGame();Bitmap b=ui.takeScreenshot();if(b==null)throw new IOException("No foreground frame");
            try{if(b.getConfig()==Bitmap.Config.HARDWARE){Bitmap copy=b.copy(Bitmap.Config.ARGB_8888,false);b.recycle();b=copy;}if(Math.abs(stickCenter(b)-522)<=5){try(FileOutputStream f=new FileOutputStream(new File(getTargetContext().getFilesDir(),label+".png"))){if(!b.compress(Bitmap.CompressFormat.PNG,100,f))throw new IOException("No released frame");}return;}}finally{b.recycle();}SystemClock.sleep(140);
        }while(SystemClock.uptimeMillis()<end);throw new IOException("Stock stick did not return to neutral: "+label);
    }
    /** No MOVE, re-DOWN or synthetic frame signal while we wait. At a few
     * frames/s a screenshot 440ms after DOWN can still be the previous buffer.
     * Check a chord to synchronize, then let Python independently read the whole
     * frame (both disks, old and new positions, and the separately drawn ring).
     * Bound the wait and retain the actual elapsed time; not a latency benchmark. */
    private void neutralDown(String name,int cx,int cy)throws IOException {
        long start=SystemClock.uptimeMillis();int y=-1;
        do{requireGame();Bitmap b=ui.takeScreenshot();if(b==null)throw new IOException("No stationary DOWN frame");
            try{
                if(b.getWidth()!=1440||b.getHeight()!=720)throw new IOException("Different gameplay surface");
                if(b.getConfig()==Bitmap.Config.HARDWARE){Bitmap copy=b.copy(Bitmap.Config.ARGB_8888,false);b.recycle();b=copy;}
                y=stickCenter(b,cx,cy);long ms=SystemClock.uptimeMillis()-start;
                if(ms<=2400 && Math.abs(y-cy)<=5){
                    try(FileOutputStream f=new FileOutputStream(new File(getTargetContext().getFilesDir(),name+".png"))){
                        if(!b.compress(Bitmap.CompressFormat.PNG,100,f))throw new IOException("No held DOWN frame");
                    }
                    result.putLong(name+"ReadMs",ms);return;
                }
            }finally{b.recycle();}
            SystemClock.sleep(80);
        }while(SystemClock.uptimeMillis()-start<2400);throw new IOException("Still-held DOWN never painted "+name+" at "+cx+","+cy+"; last chord "+y);
    }
    private void stick(String label,int x,int y,boolean floats)throws IOException {
        begin(x,y);if(floats)neutralDown(label+"Down",x,y);else shot(label+"Down");
        slide(0,0,-28);shot(label);SystemClock.sleep(800);shot(label+"Held");event(MotionEvent.ACTION_UP,1);released(label+"Up");
    }
    private void contacts(String mode)throws IOException {
        contacts=true;shot("rest");shot("still");
        if(mode.equals("button")){
            begin(164,166);shot("pressed");slide(0,104,0);shot("dragged");
            event(MotionEvent.ACTION_UP,1);awaitFrame("up",Integer.parseInt(controls.getString("crouched")),522);
            begin(164,166);SystemClock.sleep(420);slide(0,104,0);event(MotionEvent.ACTION_POINTER_DOWN|(1<<MotionEvent.ACTION_POINTER_INDEX_SHIFT),2);shot("second");look("look",1,72);
            event(MotionEvent.ACTION_POINTER_UP|(1<<MotionEvent.ACTION_POINTER_INDEX_SHIFT),2);event(MotionEvent.ACTION_UP,1);SystemClock.sleep(900);
            // The door-hand rect exists in the signed scene but is inactive in
            // this empty bedroom. Starting a right-side look there must still work.
            begin(1287,242);shot("emptyDown");look("emptyLook",0,-72);event(MotionEvent.ACTION_UP,1);
            // The second open-space finger is not allowed to steal an established
            // look (even with movement). Its release must not release finger 0.
            begin(976,300);xs[1]=850;ys[1]=290;event(MotionEvent.ACTION_POINTER_DOWN|(1<<8),2);shot("lookHeld");slide(1,-90,0);shot("otherMoved");look("ownerLook",0,68);
            event(MotionEvent.ACTION_POINTER_UP|(1<<8),2);shot("ownerAlone");look("afterLift",0,-68);event(MotionEvent.ACTION_UP,1);
        }else if(mode.equals("walkCrouch")){
            int stand=Integer.parseInt(controls.getString("standing")),crouch=Integer.parseInt(controls.getString("crouched"));
            if(stand<180 || stand>93*164 || crouch<180 || crouch>=stand)throw new IOException("Missing settled single-finger references");
            // The prior 440ms snapshots captured the previous buffer both at the
            // start of movement and after the crouch UP. Establish the visible
            // state before introducing another contact. Never inject a new MOVE
            // to wake the stick up, or choose a frame based on camera parallax.
            begin(210,522);slide(0,0,-24);awaitFrame("advancing",stand,498);xs[1]=1010;ys[1]=330;event(MotionEvent.ACTION_POINTER_DOWN|(1<<8),2);
            xs[2]=164;ys[2]=166;event(MotionEvent.ACTION_POINTER_DOWN|(2<<8),3);awaitFrame("preCrouch",stand,498,true);
            event(MotionEvent.ACTION_POINTER_UP|(2<<8),3);awaitFrame("postCrouch",crouch,498,true);
            SystemClock.sleep(1000);awaitFrame("stillWalking",crouch,498,true);look("walkingLook",1,65);
            event(MotionEvent.ACTION_POINTER_UP|(1<<8),2);event(MotionEvent.ACTION_UP,1);released("walkEnded");
        }else if(mode.equals("savedStick")){
            int cx=Integer.parseInt(controls.getString("cx")),cy=Integer.parseInt(controls.getString("cy"));
            if(Math.hypot(cx-414,cy-462)>40)throw new IOException("Not the measured Left-Middle stock edit");
            begin(1010,536);neutralDown("savedDown",1010,536);slide(0,0,-28);shot("savedDrag");SystemClock.sleep(800);shot("savedHeld");
            event(MotionEvent.ACTION_CANCEL,1);neutralDown("savedRestore",cx,cy);
        }else if(mode.equals("left")||mode.equals("right")){
            if(mode.equals("left")){stick("left",492,570,true);stick("right",1010,536,false);}else{stick("right",1010,536,true);stick("left",492,570,false);}stick("normal",210,522,false);
            begin(mode.equals("left")?492:1010,mode.equals("left")?570:536);neutralDown("beforeCancel",(int)xs[0],(int)ys[0]);event(MotionEvent.ACTION_CANCEL,1);released("cancelled");
        }else throw new IOException("Unknown fixed contact trial");
    }
    @Override public void onStart(){
        int status=Activity.RESULT_CANCELED;
        try{
            ui=getUiAutomation();AccessibilityServiceInfo info=ui.getServiceInfo();
            info.flags|=AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS | AccessibilityServiceInfo.FLAG_INCLUDE_NOT_IMPORTANT_VIEWS;ui.setServiceInfo(info);
            // Connecting an accessibility client doesn't synchronously populate windows.
            long end=SystemClock.uptimeMillis()+6000;while(!focusedGame() && SystemClock.uptimeMillis()<end)SystemClock.sleep(100);
            String mode=controls.getString("contacts");if(mode!=null){contacts(mode);status=Activity.RESULT_OK;return;}
            int stand=Integer.parseInt(controls.getString("standing")),crouch=Integer.parseInt(controls.getString("crouched"));
            if(stand<180 || stand>93*164 || crouch<180 || crouch>=stand)throw new IOException("No independent single-finger controls");
            awaitFrame("idle",stand,522);SystemClock.sleep(850);awaitFrame("still",stand,522);
            down=SystemClock.uptimeMillis();event(MotionEvent.ACTION_DOWN,1);aim(494);
            awaitFrame("walk",stand,494);
            // Finger 0 stays down at the same deflection on both sides of the posture tap.
            event(MotionEvent.ACTION_POINTER_DOWN|(1<<MotionEvent.ACTION_POINTER_INDEX_SHIFT),2);
            SystemClock.sleep(350);event(MotionEvent.ACTION_POINTER_UP|(1<<MotionEvent.ACTION_POINTER_INDEX_SHIFT),2);
            awaitFrame("crouch",crouch,494);
            // No new drag events: forward motion must continue on the still-held
            // primary finger even after the second finger has come and gone.
            SystemClock.sleep(1000);awaitFrame("moving",crouch,494);
            aim(552);awaitFrame("reverse",crouch,552);
            event(MotionEvent.ACTION_UP,1);awaitFrame("released",crouch,522);status=Activity.RESULT_OK;
        }catch(Exception e){result.putString("error",String.valueOf(e));}
        finally{if(fingers>0)try{event(MotionEvent.ACTION_CANCEL,fingers);}catch(RuntimeException ignored){}finish(status,result);}
    }
}
