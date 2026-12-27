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
            points[i]=new MotionEvent.PointerCoords();points[i].x=i==0?210:164;points[i].y=i==0?stickY:166;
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
    private int stickCenter(Bitmap frame){
        // One vertical chord of the bright default stick. Python measures the
        // complete connected disk on each of the frames that we keep.
        final int top=365;int[] px=new int[316];frame.getPixels(px,0,1,210,top,1,px.length);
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
    private void awaitFrame(String name,int expectedArea,int expectedY)throws IOException {
        long end=SystemClock.uptimeMillis()+8500;int area=-1,y=-1;
        do{
            requireGame();Bitmap frame=ui.takeScreenshot();if(frame==null)throw new IOException("No game frame");
            try{
                if(frame.getWidth()!=1440 || frame.getHeight()!=720)throw new IOException("Unexpected gameplay dimensions");
                if(frame.getConfig()==Bitmap.Config.HARDWARE){Bitmap copy=frame.copy(Bitmap.Config.ARGB_8888,false);frame.recycle();frame=copy;}
                area=postureArea(frame);y=stickCenter(frame);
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
    @Override public void onStart(){
        int status=Activity.RESULT_CANCELED;
        try{
            int stand=Integer.parseInt(controls.getString("standing")),crouch=Integer.parseInt(controls.getString("crouched"));
            if(stand<180 || stand>93*164 || crouch<180 || crouch>=stand)throw new IOException("No independent single-finger controls");
            ui=getUiAutomation();AccessibilityServiceInfo info=ui.getServiceInfo();
            info.flags|=AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS | AccessibilityServiceInfo.FLAG_INCLUDE_NOT_IMPORTANT_VIEWS;ui.setServiceInfo(info);
            // Connecting an accessibility client doesn't synchronously populate windows.
            long end=SystemClock.uptimeMillis()+6000;while(!focusedGame() && SystemClock.uptimeMillis()<end)SystemClock.sleep(100);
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
