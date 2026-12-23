package app.buffer.n1989.apkcheck;

import android.content.Context;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.ParcelFileDescriptor;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

final class Inspection {
    static final String STOCK_PKG="com.OmegaMegaGigalIntel.GrannyLegacy";
    static final String STOCK_SHA="1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c";
    private static final long LIMIT=512L*1024*1024, RESERVE=24L*1024*1024;
    private static final String INTRO="1989 Playtest Log 1.1 | APK identity and declarations\nScope: one selected APK; static inspection, not a game test.\nAndroid API: "+Build.VERSION.SDK_INT+"\n";
    private static final String END="\nWHAT THIS ESTABLISHES\nFolder or in-game menu-text import: UNKNOWN. A built-in picker or a manually created folder need not appear in the manifest.\nWorking example file/location: not established. Packaged asset names are not player installation paths.\nSubtitle actually rendered: NOT TESTED. This checker does not install, launch or change the game.\nAPK section: no document names/paths, game assets, accounts, device identifiers or system logs.\n";
    static final class Result {
        final String status, text;
        Result(boolean complete,String body) { status=complete ? "Report ready" : "Partial report"; text=INTRO+"\n"+body+END; }
    }
    static Result partial(String reason) { return new Result(false,"Inspection incomplete: "+reason+"\nUnchecked items are unknown, not negative results.\n"); }
    interface Progress { void show(String s); }
    private static String field(String s) {return s==null ? "unavailable" : s.substring(0,Math.min(s.length(),160)).replaceAll("[^A-Za-z0-9_.+() -]","?");}
    private static List<String> certs(PackageInfo p) {
        List<String> a=new ArrayList<>(); Signature[] signers=p.signingInfo==null ? null : p.signingInfo.getApkContentsSigners();
        if (signers!=null && signers.length<=8) for (Signature s:signers) a.add(BoundedRead.hex(BoundedRead.sha256().digest(s.toByteArray())));
        Collections.sort(a); return a;
    }
    private static void installed(PackageManager pm, PackageInfo p, List<String> certs, StringBuilder b) {
        if (!STOCK_PKG.equals(p.packageName)) {b.append("Installed game comparison: not applicable to selected package\n"); return;}
        try {
            PackageInfo i=pm.getPackageInfo(STOCK_PKG,PackageManager.GET_SIGNING_CERTIFICATES);
            List<String> others=certs(i);
            b.append("Installed game version: ").append(field(i.versionName)).append(" (code ").append(i.getLongVersionCode()).append(")\n");
            b.append("Installed splits reported by Android: ").append(i.splitNames==null?0:i.splitNames.length).append(" (contents not inspected)\n");
            b.append("Installed signer vs selected: ").append(certs.isEmpty() || others.isEmpty() ? "unknown" : certs.equals(others) ? "match" : "different").append('\n');
        } catch (PackageManager.NameNotFoundException | RuntimeException e) {b.append("Installed game comparison: not visible or not installed; signer match unknown\n");}
    }
    private static Object meta(Bundle b, String key) { return b==null ? null : b.get(key); }
    static Result inspect(Context c, Uri uri, CancellationSignal cancel, Progress progress) {
        File tmp=null; StringBuilder b=new StringBuilder();
        try {
            if (!"content".equals(uri.getScheme())) return partial("Choose a document with Android Files.");
            tmp=File.createTempFile("selected-", ".apk", c.getCacheDir()); File cache=c.getCacheDir();
            BoundedRead.Fingerprint fp;
            try (ParcelFileDescriptor fd=c.getContentResolver().openFileDescriptor(uri,"r",cancel)) {
                if (fd==null) return partial("The selected document is unavailable.");
                long size=fd.getStatSize(), room=cache.getUsableSpace();
                if (size>LIMIT) return partial("Input exceeds the 512 MiB inspection limit.");
                if (room<=RESERVE || (size>=0 && size>room-RESERVE)) return partial("Not enough temporary space for the selected APK.");
                long[] next={0};
                try (InputStream in=new ParcelFileDescriptor.AutoCloseInputStream(fd); FileOutputStream out=new FileOutputStream(tmp)) {
                    fp=BoundedRead.copy(in,out,LIMIT,n->{
                        cancel.throwIfCanceled();
                        if (n>=next[0]) {
                            if (cache.getUsableSpace()<=RESERVE) throw new IOException("Cache reserve reached");
                            progress.show("Reading APK · "+(n/(1024*1024))+" MiB"); next[0]=n+8L*1024*1024;
                        }
                    });
                }
                if (size>=0 && size!=fp.bytes) return partial("Document size changed during the read. Choose it again.");
            }
            b.append("SELECTED BYTES\nAPK bytes: ").append(fp.bytes).append("\nAPK SHA-256: ").append(fp.sha);
            b.append("\nReference Mobile 1.3.3 bytes: ").append(fp.bytes==301250979 && STOCK_SHA.equals(fp.sha) ? "exact match" : "not an exact match");
            b.append(" (reference is the tested release, not a publisher endorsement)\n");
            progress.show("Checking archive and declarations…"); cancel.throwIfCanceled(); Layout l;
            try {l=Layout.inspect(tmp);} catch (IOException | RuntimeException e) {
                b.append("Archive: unreadable ZIP or outside checker limits. Manifest and layout unknown. Select a single Android APK, not an APK set.\n"); return new Result(false,b.toString());
            }
            b.append("\nPACKAGED NAMES (no assets extracted)\nDirectory entries: ").append(l.entries).append("\nAsset files: ").append(l.assets);
            b.append("\nLoose mod/overlay name candidates: ").append(l.hints).append("\nBundled .roto asset names: ").append(l.roto);
            b.append("\nPackaged native ABIs: ").append(l.abis.isEmpty() ? "none recognized" : String.join(", ",l.abis));
            b.append("\nUnity layout observed: ").append(l.unity).append("\nIL2CPP library name observed: ").append(l.il2cpp).append('\n');
            if (!l.hasManifest) {b.append("No AndroidManifest.xml entry; package declarations unknown.\n");return new Result(false,b.toString());}
            cancel.throwIfCanceled(); PackageManager pm=c.getPackageManager(); PackageInfo p=pm.getPackageArchiveInfo(tmp.getPath(),
                    PackageManager.GET_META_DATA|PackageManager.GET_SIGNING_CERTIFICATES|PackageManager.GET_ACTIVITIES|PackageManager.GET_PROVIDERS);
            if (p==null || p.applicationInfo==null) {b.append("Android could not read this APK's package record. Declarations unknown.\n");return new Result(false,b.toString());}
            List<String> signers=certs(p); Bundle data=p.applicationInfo.metaData;
            Object api=meta(data,"app.buffer.n1989.ROTO_API"), slot=meta(data,"app.buffer.n1989.MENU_SUBTITLE");
            b.append("\nANDROID PACKAGE RECORD\nPackage: ").append(field(p.packageName));
            b.append("\nVersion: ").append(field(p.versionName)).append(" (code ").append(p.getLongVersionCode()).append(")\n");
            b.append("SDK: min ").append(p.applicationInfo.minSdkVersion).append(", target ").append(p.applicationInfo.targetSdkVersion).append('\n');
            b.append("Signer certificate SHA-256: ").append(signers.isEmpty() ? "unavailable" : String.join(", ",signers)).append('\n'); installed(pm,p,signers,b);
            b.append("\nDECLARED INTERFACES\nROTO API metadata: ").append(api==null ? "absent" : api instanceof Integer ? api.toString() : "not an integer");
            b.append("\nMenu subtitle metadata: ").append(slot==null ? "absent" : slot instanceof Boolean ? slot.toString() : "not a boolean");
            b.append("\n1989 subtitle declaration: ").append(Integer.valueOf(1).equals(api) && Boolean.TRUE.equals(slot) ? "v1 slot advertised; display not verified" : "v1 slot not advertised").append('\n');
            try {
                Declarations d=Declarations.read(pm,p,tmp);
                b.append("Exported launcher activities: ").append(d.launchers).append("\nExported document/share/link activities: ").append(d.handlers);
                b.append("\nExported Android DocumentsProviders: ").append(d.providers).append('\n');
            } catch (Exception e) {b.append("External intent filters: not readable by this Android parser; counts unknown.\n");return new Result(false,b.toString());}
            return new Result(true,b.toString());
        } catch (BoundedRead.Limit e) {return partial("Input exceeds the 512 MiB inspection limit.");}
        catch (IOException | RuntimeException e) {
            return b.length()==0 ? partial("Could not finish reading the document. Check access and free space, then choose it again.") :
                    new Result(false,b+"Inspection interrupted. Remaining checks unknown.\n");
        } finally {if (tmp!=null) tmp.delete();}
    }
}
