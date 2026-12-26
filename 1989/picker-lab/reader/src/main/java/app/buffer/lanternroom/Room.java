package app.buffer.lanternroom;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.InputStream;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** A small, original playable control. Knows only its own card format and Android's document picker. */
public final class Room extends Activity {
    private static final int PICK=41, READ=Intent.FLAG_GRANT_READ_URI_PERMISSION;
    private final ExecutorService io=Executors.newSingleThreadExecutor();
    private LinearLayout body;
    private Card card=Card.DEFAULT;
    private Uri candidate;
    private int generation, progress;
    private String source="Built-in route", feedback="Door closed", notice="";
    private boolean ready;
    private SharedPreferences prefs() { return getSharedPreferences("card",0); }
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved); ScrollView scroll=new ScrollView(this); scroll.setFillViewport(true);
        body=new LinearLayout(this); body.setGravity(Gravity.CENTER); body.setOrientation(LinearLayout.VERTICAL);
        int p=dp(18); body.setPadding(p,p,p,p); body.setBackgroundColor(Color.rgb(20,29,36)); scroll.addView(body); setContentView(scroll);
    }
    private int dp(int n) { return Math.round(getResources().getDisplayMetrics().density*n); }
    private void label(String s,int size,int color,boolean bold) {
        TextView t=new TextView(this); t.setText(s); t.setGravity(Gravity.CENTER); t.setTextSize(size); t.setTextColor(color);
        if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD); t.setPadding(0,dp(3),0,dp(3)); body.addView(t,-1,-2);
    }
    private void button(LinearLayout parent,String s,Runnable action,boolean weighted) {
        Button b=new Button(this); b.setText(s); b.setAllCaps(false); b.setEnabled(ready); b.setOnClickListener(v->action.run());
        parent.addView(b,weighted?new LinearLayout.LayoutParams(0,-2,1):new LinearLayout.LayoutParams(-1,-2));
    }
    private void draw() {
        body.removeAllViews(); int paper=0xfff3eddf, gold=0xffffcb70, soft=0xffc9d4da;
        label("PLAYABLE TEST CONTROL · NOT GRANNY",13,soft,true); label("Lantern Room",32,paper,true);
        if(!card.subtitle.isEmpty()) label(card.subtitle,21,gold,false);
        label(source,15,soft,false); label("Light the lanterns in order",19,paper,true);
        label(String.join(" → ",card.order),18,gold,false);
        LinearLayout row=new LinearLayout(this); row.setOrientation(LinearLayout.HORIZONTAL); body.addView(row,-1,-2);
        for(String room:Card.ROOMS)button(row,room,()->press(room),true);
        label(feedback,17,paper,true);
        button(body,"Choose lantern card",this::pick,false);
        if(prefs().contains("uri"))button(body,"Forget card",this::forget,false);
        if(!notice.isEmpty())label(notice,14,soft,false);
    }
    private void press(String room) {
        if(progress==card.order.size())progress=0;
        if(!room.equals(card.order.get(progress))) { progress=0; feedback="Wrong order · door closed"; }
        else { progress++; feedback=progress==card.order.size()?"Door open":"Lanterns lit: "+progress+" / 3"; }
        draw();
    }
    private void pick() {
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/json")
            .putExtra(Intent.EXTRA_LOCAL_ONLY,true).addFlags(READ|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        try { startActivityForResult(i,PICK); } catch(android.content.ActivityNotFoundException ex) {notice="No Android file picker available.";draw();}
    }
    private void release(Uri u) { if(u!=null)try{getContentResolver().releasePersistableUriPermission(u,READ);}catch(SecurityException ignored){} }
    private Uri stored() { String s=prefs().getString("uri",null); return s==null?null:Uri.parse(s); }
    private void forget() { release(stored()); prefs().edit().remove("uri").apply(); notice="Selection cleared."; load(); }
    private Card read(Uri u) {
        if(u==null || !"content".equals(u.getScheme()))return null;
        try(InputStream in=getContentResolver().openInputStream(u)){return in==null?null:Card.read(in);}catch(Exception invalid){return null;}
    }
    @Override protected void onActivityResult(int req,int result,Intent data) {
        super.onActivityResult(req,result,data); if(req!=PICK)return;
        candidate=result==RESULT_OK && data!=null?data.getData():null;
        notice=candidate==null?"Selection cancelled.":"";
    }
    @Override public void onResume() {super.onResume();load();}
    @Override public void onPause() {generation++;super.onPause();}
    @Override public void onDestroy(){io.shutdownNow();super.onDestroy();}
    // Re-open the selected document on return, including cold starts. Never retain a previously
    // decoded card when permission or the file has gone away. No app name or special URI required.
    private void load() {
        int request=++generation; Uri old=stored(), picked=candidate;
        ready=false; progress=0; feedback="Door closed";card=Card.DEFAULT;source="Checking selection…";draw();
        io.execute(()->{
            Card incoming=read(picked), previous=incoming==null?read(old):null;
            runOnUiThread(()->{
                if(request!=generation || isFinishing() || isDestroyed())return;
                candidate=null; Card active=previous;
                if(incoming!=null){
                    try { getContentResolver().takePersistableUriPermission(picked,READ); prefs().edit().putString("uri",picked.toString()).apply();
                        if(!picked.equals(old))release(old); active=incoming; notice="Read from your selected document.";
                    }catch(SecurityException denied){ notice="File could not be kept. Prior selection unchanged."; load(); return; }
                }else if(picked!=null)notice="Rejected card. Prior selection unchanged.";
                source=active!=null?"Selected file route":old==null?"Built-in route":"File unavailable · built-in route";
                card=active!=null?active:Card.DEFAULT; ready=true; draw();
            });
        });
    }
}
