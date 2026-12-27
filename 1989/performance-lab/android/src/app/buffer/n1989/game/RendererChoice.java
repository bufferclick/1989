package app.buffer.n1989.game;

import android.content.SharedPreferences;

/** Mobile 1.3.3 BuildSettings.m_GraphicsAPIs = [11] (OpenGLES3); neither the title
 * nor house shader banks contain a Vulkan target. A phone capability is NOT a Unity backend. */
final class RendererChoice {
    static final String AUTO="Auto", GLES="OpenGL ES 3";
    private final SharedPreferences prefs;
    private static final String SELECT="renderer", PENDING="gfx.awaitingFrame";
    String observation;
    RendererChoice(SharedPreferences prefs){this.prefs=prefs;}
    String selected(){return GLES.equals(prefs.getString(SELECT,AUTO))?GLES:AUTO;}
    void choose(String value){if(!(AUTO.equals(value)||GLES.equals(value)))throw new IllegalArgumentException();prefs.edit().putString(SELECT,value).apply();}
    String launch(String args){
        // Older UnityPlayerActivity writes the returned args back to its intent.
        // Remove stale overrides on recreation as well as on a new launcher intent.
        String clean=args==null?"":args.replaceAll("(?i)(?<!\\S)-force-(?:vulkan|gles(?:20|30|31|32)?)(?!\\S)","").trim();
        boolean abandoned=prefs.getBoolean(PENDING,false);
        boolean force=!abandoned && GLES.equals(prefs.getString(SELECT,AUTO));
        if(!prefs.edit().putString(SELECT,force?GLES:AUTO).putBoolean(PENDING,force).commit())force=false;
        return force?(clean+" -force-gles30").trim():clean.isEmpty()?null:clean;
    }
    void rendered(){if(prefs.getBoolean(PENDING,false))prefs.edit().remove(PENDING).apply();}
}
