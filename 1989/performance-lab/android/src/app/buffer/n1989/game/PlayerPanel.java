package app.buffer.n1989.game;

import android.content.res.ColorStateList;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import org.json.JSONArray;
import org.json.JSONObject;

/** Game-local menu. The immutable catalogue is the library snapshot, including disabled
 * mods, that went into this signed copy. Slot ownership, never the mod's display name,
 * decides which built-in settings are available. Imported mods can't dispatch methods. */
final class PlayerPanel {
    static final String STORE="1989.play.settings";
    final StatsActivity host; final GameSession game; final SharedPreferences prefs;
    private FrameLayout overlay; private boolean open,subPage;private Button footer; private LinearLayout sheet,body;private TextView heading;private ScrollView scroll;private String draftSection;
    private static final int INK=Color.WHITE;private static final ColorStateList BUTTON_INK=new ColorStateList(new int[][]{new int[]{android.R.attr.state_pressed},new int[]{}},new int[]{0xffb9ac98,INK});private GameLettering lettering;
    CharSequence face(String text){return lettering==null?text:lettering.face(text);}
    static final String STATS="overlay/hud/performance.json",SAT="overlay/visuals/saturation.json",SKIN="overlay/actors/granny-visual.json",HUD="overlay/controls/editor.json",ROOM="overlay/options/granny-spawn.json",MUSIC="overlay/audio/music.json";
    PlayerPanel(StatsActivity host,GameSession game){this.host=host;this.game=game;prefs=host.getSharedPreferences(STORE,0);try{lettering=new GameLettering(host);}catch(java.io.IOException unavailable){android.util.Log.w("RotoMenu","Menu typeface unavailable");}}
    int dp(float n){return Math.round(host.getResources().getDisplayMetrics().density*n);}
    private GradientDrawable surface(int color,boolean edge){GradientDrawable d=new GradientDrawable();d.setColor(color);if(edge)d.setStroke(dp(1),0xffe1ddd1);return d;}
    private TextView text(String value,int sp){TextView v=new TextView(host);v.setText(face(value));v.setTextSize(sp);v.setTextColor(INK);v.setGravity(Gravity.CENTER);v.setTypeface(Typeface.SERIF);v.setPadding(dp(8),dp(4),dp(8),dp(4));return v;}
    // Stay inside the existing Unity window: Dialog.show/dismiss changes focus and
    // can suspend rendering. Keep the same touch shield while replacing pages.
    Object pageToken(){return open?body:null;}
    void close(){if(open){open=false;overlay.setVisibility(View.GONE);host.readingMenu(false);}draftSection=null;}
    boolean back(){if(!open)return false;if(subPage)mods();else close();return true;}
    private void page(String title,boolean sub){
        subPage=sub;draftSection=null;
        if(overlay==null){
            FrameLayout root=host.findViewById(android.R.id.content);overlay=new FrameLayout(host);overlay.setClickable(true);
            overlay.setBackgroundColor(0x62000000);overlay.setOnClickListener(v->close());root.addView(overlay,-1,-1);
            sheet=new LinearLayout(host);sheet.setOrientation(1);sheet.setClickable(true);
            sheet.setBackground(surface(0xf6000000,true));sheet.setPadding(dp(12),dp(6),dp(12),dp(6));
            overlay.addView(sheet,new FrameLayout.LayoutParams(Math.min(dp(480),Math.round(root.getWidth()*.88f)),Math.round(root.getHeight()*.86f),Gravity.CENTER));
            heading=text("",23);heading.setTypeface(Typeface.SERIF,Typeface.BOLD_ITALIC);sheet.addView(heading,-1,-2);rule(sheet);
            scroll=new ScrollView(host);sheet.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
            rule(sheet);footer=button("Close",()->back());sheet.addView(footer);
        }
        // Keep the mask, header, divider, scroll viewport and navigation attached.
        // A new body is also the generation token for asynchronous draft replies.
        if(body!=null)scroll.removeView(body);body=new LinearLayout(host);body.setOrientation(1);scroll.addView(body);scroll.scrollTo(0,0);
        heading.setText(face(title));footer.setText(face(sub?"Back":"Close"));
        if(!open){open=true;overlay.setVisibility(View.VISIBLE);host.readingMenu(true);}
    }
    private void rule(LinearLayout parent){View line=new View(host);line.setBackgroundColor(0xbbece8dc);parent.addView(line,-1,dp(1));}
    private Button button(String value,Runnable tap){Button v=new Button(host);v.setSoundEffectsEnabled(false);v.setAllCaps(false);v.setText(face(value));v.setTextColor(INK);v.setTypeface(Typeface.SERIF,Typeface.BOLD_ITALIC);v.setTextSize(17);v.setPaintFlags(v.getPaintFlags()|android.graphics.Paint.UNDERLINE_TEXT_FLAG);v.setMinHeight(dp(44));v.setStateListAnimator(null);v.setBackgroundColor(Color.TRANSPARENT);v.setTextColor(BUTTON_INK);v.setOnClickListener(w->{host.clickSound();tap.run();});return v;}
    private void action(String value,Runnable f){body.addView(button(value,f),-1,-2);}
    private void note(String value){body.addView(text(value,15),-1,-2);}
    private boolean has(JSONObject row,String key){JSONArray a=row.optJSONArray("slots");if(a!=null)for(int i=0;i<a.length();i++)if(key.equals(a.optString(i)))return true;return false;}
    void mods(){page("Mod Menu",false);if(game.catalogue.length()==0)note("No mods in this game copy.");
        for(int i=0;i<game.catalogue.length();i++){JSONObject row=game.catalogue.optJSONObject(i);if(row==null)continue;String name=row.optString("name")+"  ·  "+row.optString("version");if(!row.optBoolean("on")){note(name+"  ·  Off");continue;}action(name,()->details(row));}
    }
    private void details(JSONObject row){page(row.optString("name"),true);boolean settings=false;
        if(has(row,STATS)){settings=true;for(String[] pair:new String[][]{{"fps","FPS"},{"ms","Frame time"},{"battery","Battery temperature"},{"thermal","Thermal status"}}){String key=pair[0];CheckBox c=new CheckBox(host);c.setSoundEffectsEnabled(false);c.setText(face(pair[1]));c.setTextColor(INK);c.setButtonTintList(ColorStateList.valueOf(INK));c.setChecked(prefs.getBoolean(key,true));c.setOnCheckedChangeListener((b,on)->{host.clickSound();prefs.edit().putBoolean(key,on).apply();host.refreshMeter();});body.addView(c);}
            String[] places={"Lower left","Lower right","Upper left","Upper right"};int corner=prefs.getInt("corner",0);action("Position: "+places[corner],()->{prefs.edit().putInt("corner",(corner+1)%4).apply();host.refreshMeter();details(row);});String[] names={"Ivory","Amber","Mint","Ice blue"};int color=prefs.getInt("colour",0);action("Colour: "+names[color],()->{prefs.edit().putInt("colour",(color+1)%4).apply();host.refreshMeter();details(row);});}
        if(has(row,SAT)){settings=true;TextView label=text("",16);body.addView(label);SeekBar slider=new SeekBar(host);slider.setProgressTintList(ColorStateList.valueOf(INK));slider.setThumbTintList(ColorStateList.valueOf(INK));slider.setMax(30);slider.setProgress(Math.round(prefs.getFloat("saturation",game.saturation)*10));label.setText("Saturation: "+slider.getProgress()/10f+"×");body.addView(slider,-1,dp(44));slider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){private boolean dragging;
                private void commit(float v){prefs.edit().putFloat("saturation",v).apply();host.clickSound();}
                public void onStartTrackingTouch(SeekBar s){dragging=true;}
                public void onStopTrackingTouch(SeekBar s){dragging=false;commit(s.getProgress()/10f);}
                public void onProgressChanged(SeekBar s,int n,boolean user){if(user){float v=n/10f;host.setSaturation(v);label.setText("Saturation: "+v+"×");if(!dragging)commit(v);}}
            });}
        if(has(row,SKIN)){settings=true;action("Choose Granny visual",()->host.managerPage("textures"));}
        if(has(row,HUD)){settings=true;action("Edit size and opacity preset",()->host.managerPage("controls"));note("During a run, use Pause → Controls Positioning to move any of the six controls. No install is needed.");}
        boolean budget=has(row,"overlay/graphics/render-budget.json");
        if(budget||has(row,HUD)){settings=true;CheckBox fast=option("Immediate touch delivery",host.quickTouch);fast.setOnCheckedChangeListener((b,on)->{host.quickTouch=on;prefs.edit().putBoolean("quickTouch",on).apply();});}
        if(budget){settings=true;action("Graphics budget",()->host.draft("budget","READ_DRAFT",null,false,null));action("Rendering API",this::renderer);}
        if(has(row,"overlay/player/intro.json")){settings=true;action("Intro speed",()->host.draft("intro","READ_DRAFT",null,false,null));}
        if(has(row,ROOM)){settings=true;note("Choose the starting room in Play → Options → Granny spawn before starting the run.");}
        if(has(row,LocalInventory.SLOT)){
            settings=true;note("Unlock missing items in this game copy. Coins, equipped colours and already owned items stay as they are.");
            CheckBox colours=option("Inventory colours",true),shop=option("Coin-shop purchases",true);
            TextView result=text("",15);action("Unlock missing items",()->{
                if(!colours.isChecked() && !shop.isChecked()){result.setText("Select an item group first.");return;}
                int n=LocalInventory.apply(GameSession.unityStore(host,false),colours.isChecked(),shop.isChecked());
                result.setText(n<0?"Couldn't update the local inventory.":n==0?"Already owned. Nothing changed.":"Unlocked "+n+" missing items. Reopen the Shop or Inventory to see them.");});body.addView(result);
        }
        if(has(row,MUSIC)){settings=true;action("Tracks and spider chase",()->host.draft("music","READ_DRAFT",null,false,null));}
        if(!settings)note("This mod has no adjustable game settings.");
    }
    void songError(){String text="No replacement saved. Previous track kept.";if("music".equals(draftSection))heading.setText(face(text));else message(text);}
    void message(String s){android.widget.Toast.makeText(host,s==null?"Setting unchanged":s,android.widget.Toast.LENGTH_LONG).show();}
    void draftPage(android.content.Intent state){
        String section=state.getStringExtra("section");boolean music="music".equals(section),intro="intro".equals(section);
        if(!music&&!intro&&!"budget".equals(section))return;
        int previous=section.equals(draftSection) && scroll!=null ? scroll.getScrollY() : 0;
        page(music?"Custom Music":intro?"Intro speed":"Graphics budget",true);draftSection=section;
        if(music){
            note("Choose an audio file for each part of the game. Android decodes supported songs, including MP3 and M4A. Without a custom track the original plays.");
            for(String[] item:new String[][]{{"title","Title menu"},{"background","Ordinary gameplay"},{"chase","Chase"}}){String k=item[0];boolean chosen=state.getBooleanExtra(k+".chosen",false);
                draftToggle(item[1],k,state.getBooleanExtra(k,false)).setEnabled(chosen);
                Button pick=button(chosen?"Replace track":"Add track",()->host.chooseTrack(k));pick.setContentDescription("Choose "+k+" track");body.addView(pick);}
            draftToggle("replace current chase music with the spider chase music?","spider",state.getBooleanExtra("spider",false));note("When checked, the spider also uses your chase track.");
        }else{
            boolean on=state.getBooleanExtra("on",true);action(intro?(on?"Intro: 20×":"Intro: normal"):(on?"Graphics: lower detail":"Graphics: original detail"),()->host.draft(section,"SET_DRAFT",null,!on,null));
        }
        note("Sign and install the game again to apply these build settings.");
        action("Open player to sign",()->{try{host.startActivity(new android.content.Intent().setClassName(game.manager,"app.buffer.n1989.studio.ModStudio"));}catch(android.content.ActivityNotFoundException e){message("The player is unavailable.");}});
        if(previous>0){ScrollView page=scroll;page.post(()->page.scrollTo(0,previous));}
    }
    // The checkbox reflects the last acknowledged state. An unavailable player or a
    // failed write must not leave a tick on screen that the next sign won't use.
    private CheckBox draftToggle(String label,String key,boolean current){
        CheckBox c=option(label,current);c.setOnClickListener(v->{c.setChecked(current);host.clickSound();host.draft("music","SET_DRAFT",key,!current,null);});return c;
    }
    private CheckBox option(String label,boolean on){CheckBox v=new CheckBox(host);v.setSoundEffectsEnabled(false);v.setText(face(label));v.setTextColor(INK);v.setButtonTintList(ColorStateList.valueOf(INK));v.setChecked(on);v.setOnClickListener(w->host.clickSound());body.addView(v);return v;}
    void renderer(){page("Rendering API",false);RendererChoice gfx=host.graphics;
        note("Selected: "+gfx.selected());note(gfx.observation==null?"Active renderer has not been reported by Unity.":"Active: "+gfx.observation);
        for(String api:new String[]{RendererChoice.AUTO,RendererChoice.GLES})action(api,()->{gfx.choose(api);host.rendererCaption();renderer();});
        note("Selection applies on the next launch. Vulkan is not in this build of Granny: Legacy.");}
    int color(){return new int[]{Color.WHITE,0xffffce73,0xffadf5bf,0xffb8e6ff}[prefs.getInt("colour",0)];}
}
