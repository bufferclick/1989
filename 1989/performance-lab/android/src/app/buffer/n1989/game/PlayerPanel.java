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
    private FrameLayout overlay; private boolean open,subPage;private Button footer; private LinearLayout sheet,body;private TextView heading;private ScrollView scroll;private String draftSection; private LinearLayout panes,rows,detail;private Button settings;private ScrollView library;private JSONObject selected;private boolean browsing,fromRenderer;
    private static final int INK=Color.WHITE;private static final ColorStateList BUTTON_INK=new ColorStateList(new int[][]{new int[]{android.R.attr.state_pressed},new int[]{}},new int[]{0xffcec4b5,INK});private GameLettering lettering;
    CharSequence face(String text){return lettering==null?text:lettering.face(text);}
    static final String STATS="overlay/hud/performance.json",SAT="overlay/visuals/saturation.json",SKIN="overlay/actors/granny-visual.json",HUD="overlay/controls/editor.json",ROOM="overlay/options/granny-spawn.json",MUSIC="overlay/audio/music.json";
    PlayerPanel(StatsActivity host,GameSession game){this.host=host;this.game=game;prefs=host.getSharedPreferences(STORE,0);try{lettering=new GameLettering(host);}catch(java.io.IOException unavailable){android.util.Log.w("RotoMenu","Menu typeface unavailable");}}
    private android.graphics.Bitmap[] artwork;private LinearLayout[] artTiles;
    private boolean warming,prepared;
    void prepareArt(){
        if(game.catalogue.length()==0 || artwork!=null)return;
        // Decode the bounded, game-local 72px thumbnails once, off the first
        // menu-tap/draw path. Never fetch a website image from the game.
        final android.graphics.Bitmap[] loaded=new android.graphics.Bitmap[game.catalogue.length()];
        new Thread(()->{if(lettering!=null)lettering.prepareTexture();for(int i=0;i<loaded.length;i++){
            JSONObject row=game.catalogue.optJSONObject(i);String file=row==null?"":row.optString("image");
            if(file.matches("mod-[0-9]{1,2}[.]png"))try(java.io.InputStream in=host.getAssets().open("1989-ui/"+file)){loaded[i]=android.graphics.BitmapFactory.decodeStream(in);if(loaded[i]!=null)loaded[i].prepareToDraw();}catch(java.io.IOException ignored){}
        }host.runOnUiThread(()->{if(host.isDestroyed())return;artwork=loaded;
            if(artTiles!=null)for(int i=0;i<loaded.length;i++){
                LinearLayout tile=artTiles[i];if(tile!=null && loaded[i]!=null && tile.getChildAt(0) instanceof TextView){tile.removeViewAt(0);tile.addView(icon(loaded[i]),0,new LinearLayout.LayoutParams(dp(38),dp(38)));}
            }
            prepareLibrary();});},"1989 library art").start();
    }
    // Decode off-thread, but do not add even a hidden full-screen library to
    // the window while Unity is still acquiring its original cold surface.
    private boolean gameStarted;
    void titleAvailable(){gameStarted=true;prepareLibrary();}
    private void prepareLibrary(){
        if(!gameStarted || artwork==null || overlay!=null)return;
        FrameLayout root=host.findViewById(android.R.id.content);root.post(()->{
            if(host.isDestroyed() || host.isFinishing() || overlay!=null || root.getWidth()<1 || root.getHeight()<1)return;
            warming=true;try{mods();prepared=true;}finally{warming=false;}
        });
    }
    int dp(float n){return Math.round(host.getResources().getDisplayMetrics().density*n);}
    GradientDrawable surface(int color,boolean edge){GradientDrawable d=new GradientDrawable();d.setColor(color);if(edge)d.setStroke(dp(1),0xffeeeeee);return d;}
    TextView text(String value,int sp){TextView v=new TextView(host);v.setText(face(value));v.setTextSize(sp);v.setTextColor(INK);v.setGravity(Gravity.CENTER);v.setTypeface(Typeface.SERIF);v.setPadding(dp(8),dp(4),dp(8),dp(4));return v;}
    // Stay inside the existing Unity window: Dialog.show/dismiss changes focus and
    // can suspend rendering. Keep the same touch shield while replacing pages.
    Object pageToken(){return open?body:null;}
    void close(){host.compareSongs(false);if(open){open=false;prepared=browsing;overlay.setVisibility(prepared?View.INVISIBLE:View.GONE);host.readingMenu(false);}draftSection=null;}
    boolean back(){if(!open)return false;if((draftSection!=null || fromRenderer) && selected!=null){details(selected);return true;}if(subPage)mods();else close();return true;}
    private void page(String title,boolean sub){page(title,sub,false);}
    private void page(String title,boolean sub,boolean music){
        if(!warming){prepared=false;host.compareSongs(music);}browsing=false;
        subPage=sub;draftSection=null;fromRenderer=false;
        if(overlay==null){
            FrameLayout root=host.findViewById(android.R.id.content);overlay=new FrameLayout(host);overlay.setClickable(true);
            overlay.setVisibility(View.INVISIBLE);overlay.setBackgroundColor(Color.TRANSPARENT);overlay.setOnClickListener(v->close());root.addView(overlay,-1,-1);
            sheet=new LinearLayout(host);sheet.setOrientation(1);sheet.setClickable(true);
            sheet.setGravity(Gravity.CENTER_HORIZONTAL);sheet.setBackgroundColor(Color.TRANSPARENT);sheet.setPadding(dp(12),dp(6),dp(12),dp(6));
            overlay.addView(sheet,new FrameLayout.LayoutParams(Math.min(dp(880),Math.round(root.getWidth()*.94f)),Math.round(root.getHeight()*.94f),Gravity.CENTER));
            heading=text("",28);heading.setTypeface(Typeface.SERIF,Typeface.BOLD_ITALIC);heading.setPaintFlags(heading.getPaintFlags()|android.graphics.Paint.UNDERLINE_TEXT_FLAG);sheet.addView(heading,-1,-2);
            scroll=new ScrollView(host);sheet.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
            rule(sheet);footer=button("Close",()->back());LinearLayout.LayoutParams close=new LinearLayout.LayoutParams(dp(124),-2);close.gravity=Gravity.END;close.topMargin=dp(5);sheet.addView(footer,close);
        }
        // Keep the mask, header, divider, scroll viewport and navigation attached.
        // A new body is also the generation token for asynchronous draft replies.
        // The signed catalogue cannot change in this process. Keep the actual
        // rows, selection, artwork and scroll positions rather than rebuilding
        // both panes and all of their text layouts on every Back or reopen.
        if(panes!=null)panes.setVisibility(View.GONE);scroll.setVisibility(View.VISIBLE);
        if(body!=null)scroll.removeView(body);body=new LinearLayout(host);body.setOrientation(1);body.setGravity(Gravity.CENTER_HORIZONTAL);scroll.addView(body);scroll.scrollTo(0,0);
        heading.setText(face(title));footer.setText(face(sub?"Back":"Close"));
        if(!warming && !open)reveal();
    }
    private void reveal(){open=true;overlay.bringToFront();overlay.setVisibility(View.VISIBLE);overlay.invalidate();host.readingMenu(true);}
    private void rule(LinearLayout parent){View line=new View(host);line.setBackgroundColor(0xddeeeeee);parent.addView(line,-1,dp(1));}
    Button button(String value,Runnable tap){Button v=new Button(host);v.setSoundEffectsEnabled(false);v.setAllCaps(false);v.setText(face(value));v.setTextColor(INK);v.setTypeface(Typeface.SERIF,Typeface.BOLD_ITALIC);v.setTextSize(17);v.setMinHeight(dp(40));v.setPadding(dp(10),dp(2),dp(10),dp(2));v.setStateListAnimator(null);android.graphics.drawable.StateListDrawable bg=new android.graphics.drawable.StateListDrawable();bg.addState(new int[]{android.R.attr.state_pressed},surface(0x885b554d,true));bg.addState(new int[]{},surface(0x44000000,true));v.setBackground(bg);v.setTextColor(BUTTON_INK);v.setOnClickListener(w->{host.clickSound();tap.run();});return v;}
    private void action(String value,Runnable f){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-2,-2);lp.setMargins(dp(4),dp(3),dp(4),dp(3));body.addView(button(value,f),lp);}
    private void note(String value){body.addView(text(value,15),-1,-2);}
    private boolean has(JSONObject row,String key){JSONArray a=row.optJSONArray("slots");if(a!=null)for(int i=0;i<a.length();i++)if(key.equals(a.optString(i)))return true;return false;}
    private LinearLayout column(){LinearLayout col=new LinearLayout(host);col.setOrientation(1);return col;}
    private TextView label(String value,int sp){TextView v=text(value,sp);v.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);return v;}
    private ImageView icon(android.graphics.Bitmap image){ImageView v=new ImageView(host);v.setImageBitmap(image);return v;}
    // Diagnostic timings begin at the actual Unity action, *not* the physical
    // finger or a presented game frame. They don't qualify the frame-gap test.
    void openLibrary(long action){
        if(action<0){mods();return;}
        long ui=android.os.SystemClock.uptimeMillis();boolean ready=prepared&&!open;
        mods();long built=android.os.SystemClock.uptimeMillis();
        final android.view.ViewTreeObserver tree=overlay.getViewTreeObserver();
        tree.addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener(){public boolean onPreDraw(){
            if(tree.isAlive())tree.removeOnPreDrawListener(this);
            android.util.Log.d("RotoBench","Library prepared="+ready+" queue="+(ui-action)+" open="+(built-ui)+" toPreDraw="+(android.os.SystemClock.uptimeMillis()-built));return true;
        }});
    }
    void mods(){
        if(prepared && !open){prepared=false;reveal();return;}
        page("Mod Menu",false);browsing=true;scroll.setVisibility(View.GONE);
        if(panes!=null){panes.setVisibility(View.VISIBLE);return;}
        panes=new LinearLayout(host);sheet.addView(panes,sheet.indexOfChild(scroll),new LinearLayout.LayoutParams(-1,0,1));
        library=new ScrollView(host);library.setFillViewport(false);panes.addView(library,new LinearLayout.LayoutParams(0,-1,0.43f));rows=column();library.addView(rows);
        View line=new View(host);line.setBackgroundColor(0xddeeeeee);panes.addView(line,dp(1),-1);
        LinearLayout right=column();panes.addView(right,new LinearLayout.LayoutParams(0,-1,.57f));
        ScrollView info=new ScrollView(host);right.addView(info,new LinearLayout.LayoutParams(-1,0,1));detail=column();detail.setPadding(dp(8),0,dp(4),0);info.addView(detail);
        LinearLayout actions=new LinearLayout(host);rule(right);right.addView(actions);
        settings=button("Settings",()->{if(selected!=null)details(selected);});actions.addView(settings,new LinearLayout.LayoutParams(0,-2,.42f));
        actions.addView(button("Application status",this::status),new LinearLayout.LayoutParams(0,-2,.58f));
        if(selected==null)selected=game.catalogue.optJSONObject(0);
        artTiles=new LinearLayout[game.catalogue.length()];
        for(int i=0;i<game.catalogue.length();i++){
            JSONObject row=game.catalogue.optJSONObject(i);if(row==null)continue;
            String name=row.optString("name");LinearLayout tile=new LinearLayout(host);tile.setGravity(Gravity.CENTER_VERTICAL);tile.setPadding(dp(5),dp(3),dp(3),dp(3));tile.setMinimumHeight(dp(54));
            tile.setTag(row);tile.setFocusable(true);tile.setContentDescription(name+"  ·  "+row.optString("version"));
            android.graphics.Bitmap art=artwork==null?null:artwork[i];
            artTiles[i]=tile;if(art!=null){tile.addView(icon(art),dp(38),dp(38));}else {TextView initial=text(name.isEmpty()?"·":name.substring(0,name.offsetByCodePoints(0,1)),22);initial.setBackground(surface(0x6a222222,true));tile.addView(initial,dp(38),dp(38));}
            LinearLayout copy=column();tile.addView(copy,new LinearLayout.LayoutParams(0,-2,1));TextView title=label(name,16);title.setTypeface(Typeface.SERIF,Typeface.BOLD);copy.addView(title);
            TextView shortText=label(row.optString("summary",row.optString("description")),13);shortText.setMaxLines(2);shortText.setEllipsize(android.text.TextUtils.TruncateAt.END);copy.addView(shortText);
            tile.setOnClickListener(v->{host.clickSound();selected=row;showSelected();info.scrollTo(0,0);});rows.addView(tile,-1,-2);rule(rows);
        }
        showSelected();
    }
    private void showSelected(){
        detail.removeAllViews();for(int i=0;i<rows.getChildCount();i++){View r=rows.getChildAt(i);if(r.getTag()!=null){boolean chosen=r.getTag()==selected;r.setSelected(chosen);r.setBackgroundColor(chosen?0x7356544e:Color.TRANSPARENT);}}
        settings.setEnabled(selected!=null);if(selected==null){detail.addView(label("No mods in this game copy.",17));}else{
            JSONObject row=selected;detail.addView(text(row.optString("name"),24));rule(detail);
            detail.addView(label("By "+row.optString("author")+"  ·  Version "+row.optString("version"),15));detail.addView(label(row.optString("description"),16));
            JSONArray conflicts=row.optJSONArray("conflicts");if(conflicts!=null)for(int j=0;j<conflicts.length();j++){
                JSONArray pair=conflicts.optJSONArray(j);if(pair==null)continue;
                JSONObject other=game.catalogue.optJSONObject(pair.optInt(1,-1));if(other==null)continue;
                detail.addView(label(pair.optString(0)+(pair.optBoolean(2)?": takes priority over ":": overridden by ")+other.optString("name"),14));
            }
            boolean on=row.optBoolean("on");if(!on)detail.addView(label("Off in this game copy",15));
        }
    }
    private void status(){page("Application status",true);host.applicationStatus();}
    void showStatus(String state){note(state);}
    void offerGameUpdate(){note("new sign is required, to make the change");action("sign in 1989",host::reviewUpdate);}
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
        if(has(row,HUD)){settings=true;action("Edit live layout",()->host.editHud(false));note("Drag to move. Tap a control for size and opacity. Save keeps your changes. Reset controls asks first.");}
        boolean budget=has(row,"overlay/graphics/render-budget.json");
        if(budget||has(row,HUD)){settings=true;CheckBox fast=option("Immediate touch delivery",host.quickTouch);fast.setOnCheckedChangeListener((b,on)->{host.quickTouch=on;prefs.edit().putBoolean("quickTouch",on).apply();});}
        if(budget){settings=true;action("Graphics budget",()->host.draft("budget","READ_DRAFT",null,false,null));action("Rendering API",()->renderer(true));}
        if(has(row,"overlay/player/intro.json")){settings=true;action("Intro speed",()->host.draft("intro","READ_DRAFT",null,false,null));}
        if(has(row,"overlay/controls/button-drag.json")){settings=true;note("A touch that starts on a gameplay button belongs to it until you lift. The first look finger keeps the camera until lifted. Other fingers can still walk and use buttons.");}
        if(has(row,"overlay/controls/dynamic-stick.json")){settings=true;note("Start a movement touch here and the stick moves to your finger. Lift to return it to its usual position.");String[] zones={"Bottom left","Bottom right","Top left","Top right","Left half","Right half","Whole screen"};for(int i=0;i<zones.length;i++){final int n=i;action((i==prefs.getInt("stick.zone",0)?"✓  ":"")+zones[i],()->{prefs.edit().putInt("stick.zone",n).apply();details(row);});}}
        if(has(row,ROOM)){settings=true;note("Open Play → Options → GSS to choose Granny and Grandpa’s starting rooms. Both choices are saved in this game.");}
        if(has(row,LocalInventory.SLOT)){
            settings=true;note("Unlock missing items in this game copy. Coins, equipped colours and already owned items stay as they are.");
            CheckBox colours=option("Inventory colours",true),shop=option("Coin-shop purchases",true);
            TextView result=text("",15);action("Unlock missing items",()->{
                if(!colours.isChecked() && !shop.isChecked()){result.setText("Select an item group first.");return;}
                int n=LocalInventory.apply(GameSession.unityStore(host,false),colours.isChecked(),shop.isChecked());
                result.setText(n<0?"Couldn't update the local inventory.":n==0?"Already owned. Nothing changed.":"Unlocked "+n+" missing items. Reopen the Shop or Inventory to see them.");});body.addView(result);
        }
        if(has(row,MUSIC)){settings=true;action("Tracks and spider chase",()->host.draft("music","READ_DRAFT",null,false,null));}
        if(!settings)note(!row.optBoolean("on")?"This mod is off in the installed game.":row.optJSONArray("conflicts")!=null && row.optJSONArray("conflicts").length()>0?"Another enabled mod supplies these settings.":"This mod has no adjustable game settings.");
    }
    static final String[] ENEMIES={"Granny","Grandpa"};
    private static final String[][] ROOMS={{"Basement","Living room","Bedroom","Middle floor"},{"Near garage car","Near upstairs bedrooms","Near backyard playhouse","Near old house door"}};
    int room(String actor){return Math.max(0,Math.min(3,prefs.getInt("spawn."+actor,0)));}
    void spawns(){
        page("GSS",false);LinearLayout both=new LinearLayout(host);body.addView(both,-1,-2);
        for(int a=0;a<ENEMIES.length;a++){String actor=ENEMIES[a];LinearLayout col=column();col.setGravity(Gravity.CENTER_HORIZONTAL);both.addView(col,new LinearLayout.LayoutParams(0,-2,1));col.addView(text(actor,22));rule(col);
            for(int i=0;i<ROOMS[a].length;i++){final int n=i;String place=ROOMS[a][i];boolean selected=room(actor)==i;Button b=button((selected?"✓  ":"")+place,()->{
                if(!prefs.edit().putInt("spawn."+actor,n).commit()){message("Room was not saved");return;}host.spawn(actor,n);spawns();});b.setSelected(selected);b.setContentDescription(actor+": "+place+(selected?", selected":""));col.addView(b);}
        }
        note("Saved for the next run in this game. Grandpa’s choices are named for nearby landmarks. Enemy and difficulty settings still apply.");
    }
    private android.content.Intent trackState;
    private final java.util.Map<String,TextView> fileResults=new java.util.HashMap<>();
    String kept(String k){String name=trackState==null?null:trackState.getStringExtra(k+".name");return name==null?"previous selection":name;}
    // Keep Files feedback beside the slot and leave the title and its installed
    // receipt intact. If Android recreated the activity, use the name captured
    // when opening the picker, not another slot's current label.
    void fileResult(String k,String msg){
        TextView result="music".equals(draftSection)?fileResults.get(k):null;
        if(result==null){message(msg);return;}
        result.setVisibility(View.VISIBLE);result.setText(face(msg));
        result.post(()->result.requestRectangleOnScreen(new android.graphics.Rect(0,0,result.getWidth(),result.getHeight()),false));
    }
    void message(String s){android.widget.Toast.makeText(host,s==null?"Setting unchanged":s,android.widget.Toast.LENGTH_LONG).show();}
    void draftPage(android.content.Intent state){
        String section=state.getStringExtra("section");boolean music="music".equals(section),intro="intro".equals(section);
        if(!music&&!intro&&!"budget".equals(section))return;
        int previous=section.equals(draftSection) && scroll!=null ? scroll.getScrollY() : 0;
        page(music?"Custom Music":intro?"Intro speed":"Graphics budget",true,music);draftSection=section;
        if(music){
            trackState=state;fileResults.clear();note("Compare Selected and Original here without the title music playing over them. Stop ends the preview; Back returns to the game score.");
            for(String[] item:new String[][]{{"title","Title menu"},{"background","Ordinary gameplay"},{"chase","Chase"}}){String k=item[0];boolean chosen=state.getBooleanExtra(k+".chosen",false);
                draftToggle(item[1],k,state.getBooleanExtra(k,false)).setEnabled(chosen);
                Button pick=button(chosen?"Replace track":"Add track",()->host.chooseTrack(k));pick.setContentDescription("Choose "+k+" track");body.addView(pick);note(state.getStringExtra(k+".file"));note(state.getStringExtra(k+".state"));
                TextView result=text("",15);result.setVisibility(View.GONE);result.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);body.addView(result,-1,-2);fileResults.put(k,result);
                LinearLayout ab=new LinearLayout(host);body.addView(ab);Button custom=button("Selected",()->host.preview(k,false));custom.setContentDescription("Preview selected "+k);custom.setEnabled(chosen);ab.addView(custom,new LinearLayout.LayoutParams(0,-2,1));Button orig=button("Original",()->host.preview(k,true));orig.setContentDescription("Preview original "+k);ab.addView(orig,new LinearLayout.LayoutParams(0,-2,1));ab.addView(button("Stop",host::stopPreview));}
            draftToggle("Use the chase selection for spider encounters","spider",state.getBooleanExtra("spider",false));note(state.getStringExtra("spider.state"));
        }else{
            boolean on=state.getBooleanExtra("on",true);
            if(intro){
                float current=state.getFloatExtra("speed",on?20f:1f);String value=IntroMultiplier.label(current);
                EditText speed=new EditText(host);speed.setSingleLine();speed.setTextColor(INK);speed.setSelectAllOnFocus(true);speed.setGravity(Gravity.CENTER);speed.setContentDescription("Intro multiplier");speed.setInputType(android.text.InputType.TYPE_CLASS_NUMBER|android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL);speed.setText(value);body.addView(speed,dp(145),-2);
                action("Save speed",()->{try{float v=IntroMultiplier.parse(speed.getText().toString());host.draft(section,"SET_DRAFT",Float.toString(v),true,null);}catch(NumberFormatException invalid){speed.setError("Enter a positive decimal up to 20");}});
                note("Enter a speed up to 20×. It sets the sequence and bed camera together; 1× keeps both at normal speed. Turn this setting off to use Classic Wake instead. Sign the same game to apply.");
                action(on?"Intro: "+value+"×":"Intro: off",()->host.draft(section,"SET_DRAFT",null,!on,null));
            }else action(on?"Graphics: lower detail":"Graphics: original detail",()->host.draft(section,"SET_DRAFT",null,!on,null));
        }
        boolean pending=state.getBooleanExtra("pending",false);note(music && !state.getBooleanExtra("installedKnown",false)?"No installation receipt for these music settings. Preview is not an install.":pending?"Needs game update · Apply pending changes together.":"No game update needed for these settings.");
        if(pending)offerGameUpdate();
        if(previous>0){ScrollView page=scroll;page.post(()->page.scrollTo(0,previous));}
    }
    // The checkbox reflects the last acknowledged state. An unavailable player or a
    // failed write must not leave a tick on screen that the next sign won't use.
    private CheckBox draftToggle(String label,String key,boolean current){
        CheckBox c=option(label,current);c.setOnClickListener(v->{c.setChecked(current);host.clickSound();host.draft("music","SET_DRAFT",key,!current,null);});return c;
    }
    private CheckBox option(String label,boolean on){CheckBox v=new CheckBox(host);v.setSoundEffectsEnabled(false);v.setText(face(label));v.setTextColor(INK);v.setButtonTintList(ColorStateList.valueOf(INK));v.setChecked(on);v.setOnClickListener(w->host.clickSound());body.addView(v);return v;}
    void renderer(){renderer(false);}
    private void renderer(boolean backToMod){page("Rendering API",backToMod);fromRenderer=backToMod;RendererChoice gfx=host.graphics;
        // Like stock Options: selectable controls on the left, the current
        // selection in a framed readout on the right, over the same room.
        LinearLayout columns=new LinearLayout(host);columns.setGravity(Gravity.CENTER_VERTICAL);columns.setPadding(dp(12),dp(12),dp(12),dp(14));body.addView(columns,-1,-2);
        LinearLayout choices=column();choices.setGravity(Gravity.CENTER);columns.addView(choices,new LinearLayout.LayoutParams(0,-2,1));
        TextView section=text("Graphics",21);section.setPaintFlags(section.getPaintFlags()|android.graphics.Paint.UNDERLINE_TEXT_FLAG);choices.addView(section);
        for(String api:new String[]{RendererChoice.AUTO,RendererChoice.GLES}){
            Button b=button(api,()->{gfx.choose(api);host.rendererCaption();renderer(backToMod);});boolean checked=gfx.selected().equals(api);b.setSelected(checked);if(checked)b.setPaintFlags(b.getPaintFlags()|android.graphics.Paint.UNDERLINE_TEXT_FLAG);
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(dp(145),-2);lp.setMargins(dp(4),dp(3),dp(4),dp(3));choices.addView(b,lp);
        }
        LinearLayout info=column();info.setBackground(surface(0x32000000,true));info.setPadding(dp(8),dp(6),dp(8),dp(6));columns.addView(info,new LinearLayout.LayoutParams(0,-2,1));
        info.addView(text("Selected: "+gfx.selected(),20));rule(info);info.addView(text(gfx.observation==null?"Active renderer has not been reported by Unity.":"Active: "+gfx.observation,15));rule(body);
        note("Selection applies on the next launch. This Unity build contains OpenGL ES shaders only. Vulkan needs a Vulkan-enabled game build; signing this APK again cannot add it.");}
    int color(){return new int[]{Color.WHITE,0xffffce73,0xffadf5bf,0xffb8e6ff}[prefs.getInt("colour",0)];}
}
