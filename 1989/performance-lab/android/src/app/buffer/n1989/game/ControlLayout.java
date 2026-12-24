package app.buffer.n1989.game;

import java.util.function.Consumer;

/** Restore the stock layout without enumerating game preferences. Mobile 1.3.3
 * uses a separate Customized selector for each pair of absolute coordinates. */
final class ControlLayout {
    static final String GENERATION = "app.buffer.n1989/control-layout-generation";

    static boolean onNewSign(String generation, String previous, Consumer<String> removeKey) {
        if (generation.isEmpty() || generation.equals(previous)) return false;
        for (String name : new String[]{"Crouch", "Drop", "Use", "Settings", "Joystick", "Main"}) {
            // Removing only the axes leaves the selector active: Unity interprets a
            // missing position as (0,0) in the custom anchor instead of its stock anchor.
            removeKey.accept("Customized" + name);
            removeKey.accept(name + "X");
            removeKey.accept(name + "Y");
        }
        return true;
    }
}
