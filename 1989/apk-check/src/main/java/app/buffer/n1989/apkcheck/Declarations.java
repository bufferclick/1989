package app.buffer.n1989.apkcheck;

import android.content.Intent;
import android.content.pm.ComponentInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.res.XmlResourceParser;
import android.provider.DocumentsContract;
import java.io.File;
import java.io.IOException;
import java.util.HashSet;
import java.util.Set;
import org.xmlpull.v1.XmlPullParser;
import org.xmlpull.v1.XmlPullParserException;

/** Count only manifest-advertised external interfaces. In-game pickers need not declare any. */
final class Declarations {
    private static final String ANDROID = "http://schemas.android.com/apk/res/android";
    int launchers, handlers, providers;
    private static void collect(Set<String> out, ComponentInfo[] items) {
        if (items != null) for (ComponentInfo c : items) if (c.exported) out.add(c.name);
    }
    private static boolean documentAction(String s) {
        return Intent.ACTION_VIEW.equals(s) || Intent.ACTION_EDIT.equals(s) || Intent.ACTION_SEND.equals(s) ||
                Intent.ACTION_SEND_MULTIPLE.equals(s) || Intent.ACTION_GET_CONTENT.equals(s) ||
                Intent.ACTION_OPEN_DOCUMENT.equals(s) || Intent.ACTION_OPEN_DOCUMENT_TREE.equals(s) || Intent.ACTION_CREATE_DOCUMENT.equals(s);
    }
    static Declarations read(PackageManager pm, PackageInfo p, File apk)
            throws PackageManager.NameNotFoundException, IOException, XmlPullParserException {
        Set<String> activities = new HashSet<>(), exportedProviders = new HashSet<>();
        collect(activities, p.activities); collect(exportedProviders, p.providers);
        Set<String> launch = new HashSet<>(), document = new HashSet<>(), providers = new HashSet<>();
        p.applicationInfo.sourceDir = p.applicationInfo.publicSourceDir = apk.getPath();
        try (XmlResourceParser x = pm.getResourcesForApplication(p.applicationInfo).getAssets().openXmlResourceParser("AndroidManifest.xml")) {
            boolean root=false, app=false, provider=false, isFilter=false, main=false, launcher=false, handles=false, docs=false;
            String name=null; int events=0;
            for (int kind=x.next(); kind!=XmlPullParser.END_DOCUMENT; kind=x.next()) {
                if (++events>65000 || x.getDepth()>48) throw new IOException("Manifest scan limit");
                String tag=x.getName(); int depth=x.getDepth();
                if (kind==XmlPullParser.START_TAG) {
                    if (depth==1) root="manifest".equals(tag) && p.packageName.equals(x.getAttributeValue(null,"package"));
                    if (depth==2) app=root && "application".equals(tag);
                    if (app && depth==3) {
                        boolean activity="activity".equals(tag) || "activity-alias".equals(tag); provider="provider".equals(tag);
                        name=null;
                        if (activity || provider) {
                            String n=x.getAttributeValue(ANDROID,"name");
                            if (n==null || n.isEmpty() || n.startsWith("@")) throw new IOException("Unresolved component");
                            if (n.startsWith(".")) n=p.packageName+n; else if (!n.contains(".")) n=p.packageName+"."+n;
                            if ((provider ? exportedProviders : activities).contains(n)) name=n;
                        }
                    } else if (depth==4 && name!=null) {
                        isFilter="intent-filter".equals(tag); main=launcher=handles=docs=false;
                    } else if (depth==5 && isFilter) {
                        String n=x.getAttributeValue(ANDROID,"name");
                        if ("action".equals(tag)) {
                            main |= Intent.ACTION_MAIN.equals(n); handles |= documentAction(n);
                            docs |= DocumentsContract.PROVIDER_INTERFACE.equals(n);
                        } else if ("category".equals(tag)) {
                            launcher |= Intent.CATEGORY_LAUNCHER.equals(n); handles |= Intent.CATEGORY_BROWSABLE.equals(n);
                        }
                    }
                } else if (kind==XmlPullParser.END_TAG) {
                    if (depth==4 && isFilter) {
                        if (provider && docs) providers.add(name);
                        if (!provider && main && launcher) launch.add(name);
                        if (!provider && handles) document.add(name);
                        isFilter=false;
                    }
                    if (depth==3) name=null;
                    if (depth==2) app=false;
                }
            }
            if (!root) throw new IOException("Could not identify the selected manifest");
        }
        Declarations out=new Declarations(); out.launchers=launch.size(); out.handlers=document.size(); out.providers=providers.size(); return out;
    }
}
