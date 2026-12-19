package com.buffer.grannylegacyrm;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.Collections;

/** An offline, immersive host for the touch version of the PC title scene. */
public final class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String HOME = "https://" + HOST + "/menu/index.html";
    private WebView menu;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        immersive();
        setVolumeControlStream(android.media.AudioManager.STREAM_MUSIC);
        menu = new WebView(this);
        menu.setBackgroundColor(0xff090909);
        menu.getSettings().setJavaScriptEnabled(true);
        menu.getSettings().setDomStorageEnabled(true);
        menu.getSettings().setAllowFileAccess(false);
        menu.getSettings().setAllowContentAccess(false);
        menu.getSettings().setMediaPlaybackRequiresUserGesture(false);
        menu.setWebViewClient(new LocalMenuClient());
        setContentView(menu);
        menu.loadUrl(HOME);
    }

    private static boolean local(Uri u) {
        return "https".equals(u.getScheme()) && HOST.equals(u.getHost());
    }

    private final class LocalMenuClient extends WebViewClient {
        @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri u = request.getUrl();
            String path = u.getPath();
            if ("https".equals(u.getScheme()) && "www.speedrun.com".equals(u.getHost())
                    && path != null && path.startsWith("/api/v1/") && "GET".equals(request.getMethod())) return null;
            if (local(u) && path != null && path.startsWith("/menu/") && !path.contains("..")) {
                try {
                    String range = null;
                    for (java.util.Map.Entry<String, String> header : request.getRequestHeaders().entrySet()) {
                        if ("Range".equalsIgnoreCase(header.getKey())) range = header.getValue();
                    }
                    return MenuAssets.open(getAssets(), path.substring(1), range);
                } catch (IOException missing) { /* Return a local 404, never go to the network. */ }
            }
            return new WebResourceResponse("text/plain", "UTF-8", 404, "Not found",
                    Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
        }
        @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri u = request.getUrl();
            if (!request.isForMainFrame()) return true;
            if (local(u) && "/quit".equals(u.getPath())) finishAndRemoveTask();
            else if (request.hasGesture() && "https".equals(u.getScheme()) && !local(u)) {
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); }
                catch (android.content.ActivityNotFoundException ignored) { /* No browser installed. */ }
            }
            return true;
        }
    }

    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_FULLSCREEN);
    }
    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) immersive();
    }
    @Override public void onBackPressed() {
        menu.evaluateJavascript("window.menuBack ? (menuBack(), true) : false", result -> {
            if (!"true".equals(result)) finish();
        });
    }
    @Override protected void onPause() {
        menu.evaluateJavascript("window.menuActive && menuActive(false)", null);
        menu.onPause();
        super.onPause();
    }
    @Override protected void onResume() {
        super.onResume();
        menu.onResume();
        menu.evaluateJavascript("window.menuActive && menuActive(true)", null);
    }
    @Override protected void onDestroy() {
        ((android.view.ViewGroup) menu.getParent()).removeView(menu);
        menu.destroy();
        super.onDestroy();
    }
}
