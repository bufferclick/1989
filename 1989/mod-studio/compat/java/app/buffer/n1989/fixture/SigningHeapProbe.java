package app.buffer.n1989.fixture;

import android.app.Application;
import android.util.Log;
import java.util.ArrayList;

/** Non-shipping AVD only. Keep part of this manager's Java heap occupied for
 * its entire lifetime, including PNG/ZIP work and both signature checks. No
 * change to the OS, garbage collector, game process, key or signer code. */
public final class SigningHeapProbe extends Application {
    private final ArrayList<byte[]> retained = new ArrayList<>();
    @Override public void onCreate() {
        super.onCreate();
        if (!"app.buffer.n1989.player.rehearsal".equals(getPackageName()))
            throw new IllegalStateException("Expected the compatibility fixture");
        long max = Runtime.getRuntime().maxMemory();
        long leave = 96L << 20;
        if (max > (768L << 20)) throw new IllegalStateException("Unexpected AVD heap");
        long bytes = 0;
        while (max - bytes > leave) {
            int next = (int) Math.min(1 << 20, max - bytes - leave);
            retained.add(new byte[next]);
            bytes += next;
        }
        Log.i("RotoHeapTest", "Held Java bytes=" + bytes);
    }
}
