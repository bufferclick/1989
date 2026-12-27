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

    @Override public void onCreate(Bundle unused){super.onCreate(unused);start();}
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
    private void snap(String name)throws IOException {
        requireGame();Bitmap image=ui.takeScreenshot();
        if(image==null)throw new IOException("No game frame");
        try(FileOutputStream f=new FileOutputStream(new File(getTargetContext().getFilesDir(),name+".png"))){
            if(image.getWidth()!=1440 || image.getHeight()!=720 || !image.compress(Bitmap.CompressFormat.PNG,100,f))throw new IOException("Unexpected gameplay frame");
        }finally{image.recycle();}
        result.putLong(name,SystemClock.uptimeMillis());
    }
    @Override public void onStart(){
        int status=Activity.RESULT_CANCELED;
        try{
            ui=getUiAutomation();AccessibilityServiceInfo info=ui.getServiceInfo();
            info.flags|=AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS | AccessibilityServiceInfo.FLAG_INCLUDE_NOT_IMPORTANT_VIEWS;ui.setServiceInfo(info);
            // Connecting an accessibility client doesn't synchronously populate windows.
            long end=SystemClock.uptimeMillis()+6000;while(!focusedGame() && SystemClock.uptimeMillis()<end)SystemClock.sleep(100);
            snap("idle");SystemClock.sleep(700);snap("still");
            down=SystemClock.uptimeMillis();event(MotionEvent.ACTION_DOWN,1);aim(494);
            SystemClock.sleep(500);snap("walk");
            // Finger 0 stays down at the same deflection on both sides of the posture tap.
            event(MotionEvent.ACTION_POINTER_DOWN|(1<<MotionEvent.ACTION_POINTER_INDEX_SHIFT),2);
            SystemClock.sleep(350);event(MotionEvent.ACTION_POINTER_UP|(1<<MotionEvent.ACTION_POINTER_INDEX_SHIFT),2);
            SystemClock.sleep(700);snap("crouch");
            // No new drag events: forward motion must continue on the still-held
            // primary finger even after the second finger has come and gone.
            SystemClock.sleep(850);snap("moving");
            aim(552);SystemClock.sleep(450);snap("reverse");
            event(MotionEvent.ACTION_UP,1);SystemClock.sleep(650);snap("released");status=Activity.RESULT_OK;
        }catch(Exception e){result.putString("error",String.valueOf(e));}
        finally{if(fingers>0)try{event(MotionEvent.ACTION_CANCEL,fingers);}catch(RuntimeException ignored){}finish(status,result);}
    }
}
