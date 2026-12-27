package app.buffer.n1989.game;

import android.content.SharedPreferences;
import java.lang.reflect.Proxy;
import java.util.HashMap;
import java.util.Map;
import java.util.Objects;

/** Runs on the builder JVM; no Unity, device settings, or Android userdata. */
public final class RendererChoiceTest {
    private final Map<String,Object> data = new HashMap<>();
    private final SharedPreferences prefs = (SharedPreferences) Proxy.newProxyInstance(
        getClass().getClassLoader(), new Class<?>[]{SharedPreferences.class}, (obj, method, args) -> {
            switch (method.getName()) {
                case "getBoolean": case "getString": return data.getOrDefault(args[0],args[1]);
                case "edit": return editor();
                default: throw new AssertionError("Unexpected preference read: "+method);
            }
        });
    private SharedPreferences.Editor editor() {
        Map<String,Object> pending=new HashMap<>();
        return (SharedPreferences.Editor) Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{SharedPreferences.Editor.class}, (obj, method, args) -> {
            switch(method.getName()) {
                case "putString": case "putBoolean": pending.put((String)args[0],args[1]); return obj;
                case "remove": pending.put((String)args[0],null);return obj;
                case "apply": case "commit":
                    pending.forEach((k,v)->{if(v==null)data.remove(k);else data.put(k,v);});
                    return method.getName().equals("commit")?true:null;
                default: throw new AssertionError("Unexpected preference edit: "+method);
            }
        });
    }
    private static void eq(Object a,Object b){if(!Objects.equals(a,b))throw new AssertionError(a+" != "+b);}
    private void run(){
        data.put("renderer","Vulkan");data.put("corner",2);
        RendererChoice c=new RendererChoice(prefs);
        eq(c.launch("  -force-vulkan  -window-mode "),"-window-mode");eq(data.get("renderer"),"Auto");
        c.choose(RendererChoice.GLES);eq(c.launch("-force-gles20"),"-force-gles30");
        // Recreate after an abandoned forced launch, even if Unity recycled its intent.
        c=new RendererChoice(prefs);eq(c.launch("-force-gles30"),null);eq(c.selected(),"Auto");
        c.choose(RendererChoice.GLES);eq(c.launch(null),"-force-gles30");c.rendered();
        c=new RendererChoice(prefs);eq(c.launch(null),"-force-gles30");eq(c.selected(),RendererChoice.GLES);
        c.rendered();c.choose(RendererChoice.AUTO);eq(c.launch(null),null);eq(data.get("corner"),2);
        try{c.choose("Vulkan");throw new AssertionError("Accepted an unsupported renderer");}catch(IllegalArgumentException expected){}
    }
    public static void main(String[] args){new RendererChoiceTest().run();System.out.println("Renderer migration, abandoned start, successful restart and unrelated preference passed.");}
}
