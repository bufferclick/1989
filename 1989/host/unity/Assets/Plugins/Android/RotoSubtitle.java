package app.buffer.roto;

import android.app.Activity;
import android.content.pm.ProviderInfo;
import android.net.Uri;
import android.os.Bundle;
import java.io.IOException;
import java.io.InputStream;
import java.util.regex.Pattern;

/** Android side of the author-installed Unity component. Uses only ROTO API 1. */
public final class RotoSubtitle {
    private static final String AUTHORITY = "app.buffer.n1989.overlays";
    private static final Uri PROVIDER = Uri.parse("content://" + AUTHORITY);
    private static final String PATH = "overlay/menu/subtitle.txt";
    private static final Pattern ID = Pattern.compile("[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}");
    private RotoSubtitle() {}

    public static String launchId(Activity activity) {
        try {
            String id = activity.getIntent().getStringExtra("app.buffer.n1989.LAUNCH_ID");
            return id != null && ID.matcher(id).matches() ? id : null;
        } catch (RuntimeException unavailable) { return null; }
    }
    private static boolean current(Activity activity, String id) {
        if (id == null || !id.equals(launchId(activity))) return false;
        ProviderInfo info = activity.getPackageManager().resolveContentProvider(AUTHORITY, 0);
        return info != null && "app.buffer.n1989".equals(info.packageName);
    }
    public static String read(Activity activity, String id) {
        try {
            if (!current(activity, id)) return null;
            Uri uri = PROVIDER.buildUpon().path("/v1/files/" + PATH).appendQueryParameter("launch", id).build();
            try (InputStream stream = activity.getContentResolver().openInputStream(uri)) {
                return SubtitleLine.read(stream);
            }
        } catch (IOException | RuntimeException unavailable) { return null; }
    }
    // Separate from read: the menu, not the file helper, knows whether it used the value.
    public static boolean confirm(Activity activity, String id) {
        try {
            if (!current(activity, id)) return false;
            Bundle data = new Bundle(); data.putString("path", PATH);
            Bundle reply = activity.getContentResolver().call(PROVIDER, "applied", id, data);
            return reply != null && reply.getBoolean("accepted", false);
        } catch (RuntimeException inactive) { return false; }
    }
}
