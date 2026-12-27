package app.buffer.n1989.game;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Color;
import android.os.BatteryManager;
import android.os.Build;
import android.os.PowerManager;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.TextView;
import java.util.Locale;

/** Public OS readings only; no sensors are polled in the touch/render callback.
 * Battery temperature is not CPU, skin or ambient temperature. Thermal status is a category. */
final class DeviceHeat {
    private final Activity activity;
    private final TextView label;
    private boolean visible,registered;
    private String battery="—",thermal="unavailable";
    private Thermal29 listener;
    private boolean batteryOn=true,thermalOn=true; private int corner=0;private long lastBroadcast;private boolean initial;
    private final Runnable age=new Runnable(){public void run(){if(visible){draw();label.postDelayed(this,30000);}}};
    void configure(boolean b,boolean t,int color,int n){batteryOn=b;thermalOn=t;corner=n;label.setTextColor(color);place();draw();}
    private void place(){FrameLayout.LayoutParams lp=(FrameLayout.LayoutParams)label.getLayoutParams();if(lp==null)return;
        int side=(corner&1)==0?Gravity.RIGHT:Gravity.LEFT;
        View parent=(View)label.getParent();if(parent!=null && label.getHeight()+lp.bottomMargin+2>parent.getHeight()*32L/720)side=Gravity.CENTER_HORIZONTAL;
        int g=(corner>=2?Gravity.TOP:Gravity.BOTTOM)|side;if(lp.gravity!=g){lp.gravity=g;label.setLayoutParams(lp);}}

    private final BroadcastReceiver receiver=new BroadcastReceiver(){
        @Override public void onReceive(Context c,Intent i){if(visible){initial=isInitialStickyBroadcast();if(!initial)lastBroadcast=android.os.SystemClock.elapsedRealtime();readBattery(i);}}
    };
    DeviceHeat(Activity a, FrameLayout parent,int pad){
        activity=a;label=new TextView(a);label.setTextSize(10);label.setIncludeFontPadding(false);
        label.setTextColor(Color.WHITE);label.setBackgroundColor(0xff141414);label.setAlpha(.70f);
        label.setPadding(pad,pad/2,pad,pad/2);label.setClickable(false);label.setFocusable(false);
        FrameLayout.LayoutParams pos=new FrameLayout.LayoutParams(-2,-2,Gravity.BOTTOM|Gravity.RIGHT);
        // Stock Options → Continue ends at y=687 on a 720px canvas. The FPS
        // inset used to lift this *other* label over the bottom of that button.
        // Keep the heat reading inside the bottom strip, not on top of a control.
        pos.setMargins(pad*2,0,pad*2+2,Math.max(1,pad/3));label.setSingleLine(true);
        label.setVisibility(View.GONE);parent.addView(label,pos);
        View.OnLayoutChangeListener place=(v,l,t,r,b,ol,ot,or_,ob)->{
            if(label.getHeight()==0 || parent.getHeight()==0)return;
            place();
        };
        label.addOnLayoutChangeListener(place);parent.addOnLayoutChangeListener(place);
    }
    private void draw(){long mins=(android.os.SystemClock.elapsedRealtime()-lastBroadcast)/60000;
        String ageNote=initial?" (last reported)":mins>=1?" ("+mins+"m since update)":"";
        label.setText((batteryOn?"Battery: "+battery+ageNote:"")+(batteryOn&&thermalOn?" · ":"")+(thermalOn?"Thermal: "+thermal:""));}
    private void readBattery(Intent i){
        boolean valid=i!=null && i.getBooleanExtra(BatteryManager.EXTRA_PRESENT,true) && i.hasExtra(BatteryManager.EXTRA_TEMPERATURE);
        int tenths=valid?i.getIntExtra(BatteryManager.EXTRA_TEMPERATURE,Integer.MIN_VALUE):Integer.MIN_VALUE;
        battery=tenths>=-500 && tenths<=1200?String.format(Locale.ROOT,"%.1f °C",tenths/10.):"unavailable";draw();
    }
    void show(boolean on){
        on=on&&(batteryOn||thermalOn);if(visible==on)return;visible=on;label.setVisibility(on?View.VISIBLE:View.GONE);
        if(!on){label.removeCallbacks(age);if(registered){activity.unregisterReceiver(receiver);registered=false;}
            if(listener!=null){listener.stop();listener=null;}return;}
        battery=thermal="unavailable";initial=true;draw();label.postDelayed(age,30000);
        try{Intent sticky=activity.registerReceiver(receiver,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));registered=true;readBattery(sticky);}
        catch(SecurityException unavailable){readBattery(null);}
        if(Build.VERSION.SDK_INT>=29){try{listener=new Thermal29();listener.start();}catch(RuntimeException unavailable){thermal="unavailable";draw();}}
    }
    @android.annotation.TargetApi(29)
    private final class Thermal29 implements PowerManager.OnThermalStatusChangedListener {
        private final PowerManager power=activity.getSystemService(PowerManager.class);
        private boolean listening;
        void start(){if(power!=null){power.addThermalStatusListener(this);listening=true;onThermalStatusChanged(power.getCurrentThermalStatus());}}
        void stop(){if(listening){power.removeThermalStatusListener(this);listening=false;}}
        @Override public void onThermalStatusChanged(int status){
            if(!visible || listener!=this)return;
            String[] names={"none","light","moderate","severe","critical","emergency","shutdown"};
            thermal=status>=0 && status<names.length?names[status]:"unavailable";draw();
        }
    }
}
