package app.buffer.n1989.apkcheck;
import android.content.Context;
import java.io.File;

final class Scratch {
    private static boolean swept;
    /** On a new process only. Never touch shared storage, another app or an active reader. */
    static synchronized void sweepOnce(Context app){
        if(swept)return;swept=true;File[] left=app.getCacheDir().listFiles((d,n)->(n.startsWith("selected-")&&n.endsWith(".apk"))||(n.startsWith("review-")&&n.endsWith(".mp4")));
        if(left!=null)for(File f:left)f.delete();
    }
}
