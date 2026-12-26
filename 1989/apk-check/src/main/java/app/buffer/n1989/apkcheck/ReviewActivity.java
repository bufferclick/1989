package app.buffer.n1989.apkcheck;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.Handler;
import android.os.Looper;
import android.text.InputFilter;
import android.view.View;
import android.view.WindowInsets;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import java.io.IOException;
import java.util.ArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Foreground review of one already-recorded document. No access to the game while the player uses it. */
public final class ReviewActivity extends Activity {
    static final String RESULT="reviewText";
    private Model model;private TextView status, position, notes;private SeekBar seek;private ImageView image;
    private LinearLayout controls;private Button use,add,undo,jump;private EditText entry;private Spinner kind;
    private static final class Model {
        final Context app;final ExecutorService worker=Executors.newSingleThreadExecutor();final Handler ui=new Handler(Looper.getMainLooper());
        final CancellationSignal cancel=new CancellationSignal();volatile boolean closed;volatile int generation;
        // reader is opened, used and released on worker; t, picture, view and cursor are UI-thread state.
        ClipReader reader; Timeline t; Bitmap picture;ReviewActivity view;
        String status="Opening local recording…"; int cursor; boolean fetching;
        Model(Context c){app=c;Scratch.sweepOnce(c);}
        void show(){if(!closed && view!=null)view.render();}
        void post(Runnable r){ui.post(()->{if(!closed)r.run();});}
        void load(Uri uri, Bundle saved){worker.execute(()->{
            try{
                reader=ClipReader.open(app,uri,cancel,s->post(()->{status=s;show();}));Timeline loaded=reader.timeline;
                post(()->{t=loaded;int target=0;if(saved!=null && t.sha.equals(saved.getString("clipSha"))){
                    int[] offsets=saved.getIntArray("offsets"),kinds=saved.getIntArray("kinds");ArrayList<String> texts=saved.getStringArrayList("notes");
                    if(offsets!=null&&kinds!=null&&texts!=null)for(int i=0;i<Math.min(Math.min(offsets.length,kinds.length),Math.min(Timeline.MAX_MARKS,texts.size()));i++)t.mark(offsets[i],kinds[i],texts.get(i));
                    target=saved.getInt("cursor",0);
                }seek(target);});
            }catch(ClipReader.BadClip e){post(()->{status=e.getMessage();show();});}
            catch(IOException|RuntimeException e){post(()->{status="Could not read this local MP4. Trim it, check free space, or choose another clip.";show();});}
        });}
        void seek(int requested){if(t==null || closed)return;int ms=Math.min(t.duration-1,Math.max(0,requested)),id=++generation;
            cursor=ms;picture=null;fetching=true;status="Decoding selected frame…";show();worker.execute(()->{
                if(closed||generation!=id)return;Bitmap frame=null;try{frame=reader.frame(ms);}catch(RuntimeException ignored){}
                Bitmap done=frame;ui.post(()->{if(closed||generation!=id){if(done!=null)done.recycle();return;}
                    picture=done;fetching=false;status=done==null?"No frame at this position. Try a different time.":"Frame ready";show();});
            });}
        void close(){closed=true;view=null;cancel.cancel();worker.execute(()->{if(reader!=null)reader.close();});worker.shutdown();}
    }
    @Override protected void onCreate(Bundle saved){super.onCreate(saved);
        model=(Model)getLastNonConfigurationInstance();boolean fresh=model==null;if(fresh)model=new Model(getApplicationContext());
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.setBackgroundColor(0xfff5f5f5);
        if(Build.VERSION.SDK_INT>=35)scroll.setOnApplyWindowInsetsListener((v,i)->{android.graphics.Insets a=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());v.setPadding(a.left,a.top,a.right,a.bottom);return i;});
        LinearLayout pad=new LinearLayout(this);pad.setOrientation(LinearLayout.VERTICAL);pad.setPadding(dp(18),dp(14),dp(18),dp(22));pad.setFocusableInTouchMode(true);scroll.addView(pad);
        TextView eyebrow=label("1989   /   RECORDING REVIEW",12);eyebrow.setLetterSpacing(.12f);pad.addView(eyebrow);
        TextView title=label("Review the playtest",26);title.setTypeface(Typeface.DEFAULT,Typeface.BOLD);pad.addView(title);
        status=label("",15);status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);pad.addView(status);
        use=btn("Use timeline",v->done());pad.addView(use);
        controls=new LinearLayout(this);controls.setOrientation(LinearLayout.VERTICAL);pad.addView(controls);
        image=new ImageView(this);image.setScaleType(ImageView.ScaleType.FIT_CENTER);image.setBackgroundColor(0xff171717);image.setContentDescription("Selected video frame. Tap to enlarge.");controls.addView(image,new LinearLayout.LayoutParams(-1,dp(178)));image.setOnClickListener(v->enlarge());
        position=label("",15);position.setTypeface(Typeface.MONOSPACE);controls.addView(position);
        seek=new SeekBar(this);seek.setContentDescription("Clip position");controls.addView(seek);
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            boolean dragging;public void onStartTrackingTouch(SeekBar s){dragging=true;} public void onStopTrackingTouch(SeekBar s){dragging=false;model.seek(s.getProgress());}
            public void onProgressChanged(SeekBar s,int value,boolean user){if(user&&!dragging){model.seek(value);return;}if(user){position.setText("Requested: "+Timeline.time(value));add.setEnabled(false);}}
        });
        LinearLayout nav=row(controls);part(nav,btn("−1 s",v->model.seek(model.cursor-1000)));part(nav,btn("+1 s",v->model.seek(model.cursor+1000)));
        jump=btn("Next change",v->{int n=model.t.candidateAfter(model.cursor);if(n>=0)model.seek(n);});part(nav,jump);
        controls.addView(label("Changes are brightness differences, not detected taps. Scrub to any frame; tap it to enlarge.",14));
        kind=new Spinner(this);kind.setContentDescription("Marker category");ArrayAdapter<String> choices=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,Timeline.KINDS);choices.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);kind.setAdapter(choices);controls.addView(kind);
        entry=new EditText(this);entry.setSingleLine();entry.setHint("Describe the visible menu or result");entry.setFilters(new InputFilter[]{new InputFilter.LengthFilter(Timeline.MAX_TEXT)});controls.addView(entry);
        LinearLayout actions=row(controls);add=btn("Add marker",v->mark());undo=btn("Undo last",v->{model.t.undo();model.status="Last marker removed";render();});part(actions,add);part(actions,undo);
        notes=label("",14);controls.addView(notes);
        pad.addView(label("Only sampled brightness changes, clip facts and your notes go in the text report. Don’t enter account or personal details.",13));
        if(saved!=null){entry.setText(saved.getString("draft",""));int k=saved.getInt("kind",0);kind.setSelection(k>=0&&k<Timeline.KINDS.length?k:0);}
        setContentView(scroll);model.view=this;render();if(fresh)model.load(getIntent().getData(),saved);
    }
    private int dp(int v){return Math.round(v*getResources().getDisplayMetrics().density);}
    private TextView label(String s,int sp){TextView t=new TextView(this);t.setText(s);t.setTextSize(sp);t.setTextColor(0xff191919);t.setPadding(0,dp(4),0,dp(4));return t;}
    private Button btn(String s,View.OnClickListener listener){Button b=new Button(this);b.setAllCaps(false);b.setText(s);b.setOnClickListener(listener);return b;}
    private LinearLayout row(LinearLayout p){LinearLayout r=new LinearLayout(this);r.setOrientation(LinearLayout.HORIZONTAL);p.addView(r);return r;}
    private void part(LinearLayout r,View v){r.addView(v,new LinearLayout.LayoutParams(0,-2,1));}
    private void render(){Timeline t=model.t;status.setText(model.status);use.setEnabled(t!=null);controls.setVisibility(t==null?View.GONE:View.VISIBLE);if(t==null)return;
        seek.setMax(t.duration-1);seek.setProgress(model.cursor);position.setText("Position "+Timeline.time(model.cursor)+" / "+Timeline.time(t.duration));
        image.setImageBitmap(model.picture);image.setEnabled(model.picture!=null);jump.setEnabled(t.candidateAfter(-1)>=0);
        add.setEnabled(!model.fetching&&model.picture!=null&&t.marks.size()<Timeline.MAX_MARKS);undo.setEnabled(!t.marks.isEmpty());
        StringBuilder b=new StringBuilder("Player markers: ").append(t.marks.size()).append(" / ").append(Timeline.MAX_MARKS);for(Timeline.Mark m:t.ordered())b.append('\n').append(m.line());notes.setText(b);
    }
    private void mark(){if(model.t==null||model.picture==null||model.fetching)return;
        if(!model.t.mark(model.cursor,kind.getSelectedItemPosition(),entry.getText().toString())){entry.setError("Enter a short observation (up to 48 markers per clip).");return;}
        entry.setText("");((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(entry.getWindowToken(),0);entry.clearFocus();
        model.status="Marker added";render();
    }
    private void enlarge(){if(model.picture==null)return;ImageView still=new ImageView(this);still.setAdjustViewBounds(true);still.setScaleType(ImageView.ScaleType.FIT_CENTER);still.setImageBitmap(model.picture);
        new AlertDialog.Builder(this).setTitle(Timeline.time(model.cursor)).setView(still).setPositiveButton("Back to timeline",null).show();}
    private void done(){if(model.t==null)return;
        if(!Timeline.clean(entry.getText().toString()).isEmpty()){entry.setError("Add this marker or clear the draft before using the timeline.");entry.requestFocus();return;}
        setResult(RESULT_OK,new Intent().putExtra(RESULT,model.t.report()));finish();}
    @Override public void onBackPressed(){if((model.t==null||model.t.marks.isEmpty())&&entry.length()==0){super.onBackPressed();return;}
        new AlertDialog.Builder(this).setTitle("Discard this review?").setMessage("Use timeline to keep the markers in your report.").setNegativeButton("Keep reviewing",null).setPositiveButton("Discard",(d,w)->finish()).show();}
    @Override protected void onSaveInstanceState(Bundle out){super.onSaveInstanceState(out);out.putString("draft",entry.getText().toString());out.putInt("kind",kind.getSelectedItemPosition());
        Timeline t=model.t;if(t==null)return;out.putInt("cursor",model.cursor);out.putString("clipSha",t.sha);int n=t.marks.size();int[] ms=new int[n],k=new int[n];ArrayList<String> text=new ArrayList<>();
        for(int i=0;i<n;i++){Timeline.Mark m=t.marks.get(i);ms[i]=m.ms;k[i]=m.kind;text.add(m.text);}out.putIntArray("offsets",ms);out.putIntArray("kinds",k);out.putStringArrayList("notes",text);}
    @Override public Object onRetainNonConfigurationInstance(){model.view=null;return model;}
    @Override protected void onDestroy(){if(model.view==this)model.view=null;if(!isChangingConfigurations())model.close();super.onDestroy();}
}
