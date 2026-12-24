package app.buffer.n1989.game;

import java.util.function.Consumer;

/** Deliberately do not enumerate game preferences. Only the six authored controls
 * have disposable coordinates. Unknown and future settings and progress stay intact. */
final class ControlLayout {
    static final String GENERATION = "app.buffer.n1989/control-layout-generation";

    static boolean onNewSign(String generation, String previous, Consumer<String> removeKey) {
        if (generation.isEmpty() || generation.equals(previous)) return false;
        for (String name : new String[]{"Crouch", "Drop", "Use", "Settings", "Joystick", "Main"}) {
            removeKey.accept(name + "X");
            removeKey.accept(name + "Y");
        }
        return true;
    }
}
