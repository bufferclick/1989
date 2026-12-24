package app.buffer.n1989.game;

import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.Toast;

/** A tap opens the reward; dragging never grants or toggles. Coordinates are window-local
 * and deliberately not written to preferences or instance state. The rest passes touch to Unity. */
final class RewardMenu {
    private static float clamp(float v, int max) { return Math.max(0, Math.min(v, Math.max(0,max))); }
    static void attach(FrameLayout root, GameSession game) {
        Button handle = new Button(root.getContext()), grant = new Button(root.getContext());
        handle.setText("Mods"); handle.setContentDescription("Mod menu");
        grant.setText("+" + game.award + " gold"); grant.setVisibility(View.GONE);
        for (Button b : new Button[]{handle,grant}) {
            b.setAllCaps(false); b.setSaveEnabled(false);
            root.addView(b,new FrameLayout.LayoutParams(-2,-2,Gravity.TOP|Gravity.LEFT));
        }
        Runnable placeGrant = () -> {
            grant.setX(clamp(handle.getX(), root.getWidth()-grant.getWidth()));
            float below = handle.getY()+handle.getHeight();
            grant.setY(clamp(below+grant.getHeight()<=root.getHeight()?below:handle.getY()-grant.getHeight(),root.getHeight()-grant.getHeight()));
        };
        root.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->{
            if(or==ol || ob==ot) {handle.setX(root.getWidth()*.81f);handle.setY(root.getHeight()*.50f);}
            handle.setX(clamp(handle.getX(),root.getWidth()-handle.getWidth()));handle.setY(clamp(handle.getY(),root.getHeight()-handle.getHeight()));placeGrant.run();
        });
        handle.setOnClickListener(v->{boolean open=grant.getVisibility()!=View.VISIBLE;grant.setVisibility(open?View.VISIBLE:View.GONE);if(open)grant.post(placeGrant);});
        grant.setOnClickListener(v->{boolean saved=game.awardGold();Toast.makeText(root.getContext(),saved?"Added "+game.award+" gold":"Gold was not changed",Toast.LENGTH_SHORT).show();});
        handle.setOnTouchListener(new View.OnTouchListener(){
            final int slop=ViewConfiguration.get(root.getContext()).getScaledTouchSlop();float x,y,startX,startY;boolean dragged;
            @Override public boolean onTouch(View v, MotionEvent e) {
                float dx=e.getRawX()-x,dy=e.getRawY()-y;
                switch(e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:x=e.getRawX();y=e.getRawY();startX=v.getX();startY=v.getY();dragged=false;return true;
                    case MotionEvent.ACTION_MOVE:
                        if(Math.hypot(dx,dy)>slop)dragged=true;
                        if(dragged){v.setX(clamp(startX+dx,root.getWidth()-v.getWidth()));v.setY(clamp(startY+dy,root.getHeight()-v.getHeight()));placeGrant.run();}return true;
                    case MotionEvent.ACTION_UP:if(!dragged)v.performClick();return true;
                    case MotionEvent.ACTION_CANCEL:return true;
                    default:return true;
                }
            }
        });
    }
}
