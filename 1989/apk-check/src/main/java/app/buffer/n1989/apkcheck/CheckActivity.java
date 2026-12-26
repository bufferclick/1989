package app.buffer.n1989.apkcheck;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.Handler;
import android.os.Looper;
import android.provider.DocumentsContract;
import android.view.View;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** System picker in, system save dialog out. No background service or persistent URI grants. */
public final class CheckActivity extends Activity {
    private static final int PICK=1, SAVE=2, CLIP=3, REVIEW=4, INK=0xff171717, PAPER=0xfff5f5f5;
    private static final String READY="Choose an APK, a recording, or both.";
    private Session session; private Button choose, clip, save; private TextView status, preview;
    private static final class Session {
        final Context app; final ExecutorService work=Executors.newSingleThreadExecutor();
        final Handler main=new Handler(Looper.getMainLooper()); final CancellationSignal cancel=new CancellationSignal();
        CheckActivity screen; String message=READY, report="", timeline=""; boolean busy, closed;
        Session(Context app) {this.app=app;Scratch.sweepOnce(app);}
        String text(){
            if(timeline.isEmpty())return report;
            return (report.isEmpty()?"1989 Playtest Log 1.1 | APK not supplied; game identity unknown.\n":report)+"\n"+timeline;
        }
        void render() {if (screen!=null && !closed) screen.render();}
        void note(String s) {message=s; render();}
        void inspect(Uri uri) {
            if(!report.isEmpty())timeline=""; // Replacing a measured build must not silently reuse its previous notes.
            busy=true; report=""; note("Reading APK…");
            work.execute(()->{
                Inspection.Result r=Inspection.inspect(app,uri,cancel,s->main.post(()->{if (!closed) note(s);}));
                main.post(()->{if (!closed) {report=r.text; busy=false; note(r.status);}});
            });
        }
        void export(Uri uri) {
            String text=text(); busy=true; note("Saving…");
            work.execute(()->{
                String outcome="Report saved";
                try (OutputStream out=app.getContentResolver().openOutputStream(uri,"wt")) {
                    if (out==null) throw new IOException(); out.write(text.getBytes(StandardCharsets.UTF_8));
                } catch (IOException | RuntimeException e) {outcome="Could not save. Choose a writable destination and try again.";}
                String result=outcome; main.post(()->{if (!closed) {busy=false;note(result);}});
            });
        }
        void close() {closed=true; screen=null; cancel.cancel(); work.shutdownNow();}
    }
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state); session=(Session)getLastNonConfigurationInstance();
        if (session==null) {
            session=new Session(getApplicationContext());
            if (state!=null) {session.report=state.getString("report","");session.timeline=state.getString("timeline",""); session.message=state.getBoolean("busy") ? "Operation interrupted. Choose the APK or save again." : state.getString("message",READY);}
        }
        ScrollView scroll=new ScrollView(this); scroll.setFillViewport(true); scroll.setBackgroundColor(PAPER);
        if (Build.VERSION.SDK_INT>=35) scroll.setOnApplyWindowInsetsListener((v,insets)->{
            android.graphics.Insets a=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
            v.setPadding(a.left,a.top,a.right,a.bottom);return insets;
        });
        LinearLayout col=new LinearLayout(this); col.setOrientation(LinearLayout.VERTICAL); col.setPadding(dp(22),dp(24),dp(22),dp(24)); scroll.addView(col);
        TextView over=text("1989   /   PLAYTEST",13); over.setLetterSpacing(.12f); over.setTypeface(Typeface.DEFAULT,Typeface.BOLD); col.addView(over);
        TextView title=text("Playtest Log",34); title.setTypeface(Typeface.DEFAULT,Typeface.BOLD); add(col,title,5);
        add(col,text("Record the game with Android’s Screen record first. Choose one app if offered, leave the microphone off, then stop recording. Only select a clip showing the game.",16),9);
        add(col,text("Choose the APK for build facts and a local MP4 for timed menu observations. This app never watches other apps.",14),12);
        choose=button("Choose APK",true); add(col,choose,14); clip=button("Review a recording",true);add(col,clip,4); save=button("Save logs.txt",false); add(col,save,4);
        status=text("",15); status.setTypeface(Typeface.DEFAULT,Typeface.BOLD); status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE); add(col,status,15);
        preview=text("",13); preview.setTypeface(Typeface.MONOSPACE); preview.setTextIsSelectable(true); preview.setPadding(dp(12),dp(10),dp(12),dp(10)); preview.setBackgroundColor(0xffffffff); add(col,preview,10);
        choose.setOnClickListener(v->pick());clip.setOnClickListener(v->pickClip()); save.setOnClickListener(v->save()); setContentView(scroll); session.screen=this;render();
    }
    private int dp(float n) {return Math.round(n*getResources().getDisplayMetrics().density);}
    private TextView text(String s,int sp) {TextView t=new TextView(this);t.setText(s);t.setTextSize(sp);t.setTextColor(INK); return t;}
    private Button button(String s,boolean dark) {
        Button b=new Button(this); b.setText(s);b.setAllCaps(false);b.setMinHeight(dp(48));b.setTextColor(dark ? 0xffffffff : INK);
        b.setBackgroundTintList(ColorStateList.valueOf(dark ? INK : 0xffdddddd)); return b;
    }
    private void add(LinearLayout layout,View v,int top) {LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(top);layout.addView(v,lp);}
    private void render() {
        choose.setEnabled(!session.busy); clip.setEnabled(!session.busy);String text=session.text();save.setEnabled(!session.busy && !text.isEmpty());save.setAlpha(save.isEnabled()?1:.52f);
        status.setText(session.message);if (!text.contentEquals(preview.getText())) preview.setText(text);
        preview.setVisibility(text.isEmpty()?View.GONE:View.VISIBLE);
    }
    private void openFiles(Intent intent,int request) {
        // Suggested starting location only; Android grants access solely to the document picked.
        // Vendors without this root can ignore the suggestion. No storage path is opened here.
        intent.putExtra(DocumentsContract.EXTRA_INITIAL_URI,DocumentsContract.buildDocumentUri("com.android.externalstorage.documents","primary:Download"));
        try {startActivityForResult(intent,request);} catch (ActivityNotFoundException e) {session.note("Android Files is unavailable.");}
    }
    private void pick() {
        // APK providers disagree about MIME types. Validate the selected bytes, not the suffix or MIME.
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_LOCAL_ONLY,true);
        openFiles(i,PICK);
    }
    private void pickClip() {
        openFiles(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("video/*").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_LOCAL_ONLY,true),CLIP);
    }
    private void save() {
        if (session.text().isEmpty()) return;
        Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("text/plain").addCategory(Intent.CATEGORY_OPENABLE)
                .putExtra(Intent.EXTRA_TITLE,"logs.txt").putExtra(Intent.EXTRA_LOCAL_ONLY,true);
        openFiles(i,SAVE);
    }
    @Override protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);if(session.busy)return;
        if(request==REVIEW){String r=result==RESULT_OK&&data!=null?data.getStringExtra(ReviewActivity.RESULT):null;
            if(r!=null && r.length()<=32768){session.timeline=r;session.note("Timeline included · ready to save");}
            else session.note("Review cancelled. Previous report unchanged.");return;
        }
        if(request!=PICK && request!=SAVE && request!=CLIP)return;
        Uri u=data==null ? null : data.getData();
        if (result!=RESULT_OK || u==null) {session.note(request==SAVE ? "Save cancelled. Your report is still here." : "Selection cancelled.");return;}
        if (!"content".equals(u.getScheme())) {session.note("Select a document using Android Files.");return;}
        if(request==CLIP)startActivityForResult(new Intent(this,ReviewActivity.class).setData(u).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION),REVIEW);
        else if (request==PICK) session.inspect(u); else if (!session.text().isEmpty()) session.export(u);
    }
    @Override public Object onRetainNonConfigurationInstance() {session.screen=null;return session;}
    @Override protected void onSaveInstanceState(Bundle out) {super.onSaveInstanceState(out);out.putString("report",session.report);out.putString("timeline",session.timeline);out.putString("message",session.message);out.putBoolean("busy",session.busy);}
    @Override protected void onDestroy() {if (session.screen==this) session.screen=null;if (!isChangingConfigurations()) session.close();super.onDestroy();}
}
