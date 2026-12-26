// Windows-only test double for a background/interactive Editor. Not shipped.
// The tests verify a real NTFS sharing violation, a real Restart Manager owner,
// and a normal WM_CLOSE on a hidden window. No Unity, import, build or network.
using System;
using System.IO;
using System.Windows.Forms;

internal sealed class Listener : NativeWindow {
    internal Listener() { CreateHandle(new CreateParams {Caption = "Builder lock test"}); }
    protected override void WndProc(ref Message msg) {
        if (msg.Msg == 0x0010) { // WM_CLOSE
            File.WriteAllText("close-received", "yes");
            if (!File.Exists("ignore-close")) Application.ExitThread();
            return;
        }
        base.WndProc(ref msg);
    }
    [STAThread] private static void Main() {
        // CWD is a private test directory. Keep all launch arguments realistic.
        using (var file = new FileStream(File.ReadAllText("marker-path"), FileMode.OpenOrCreate,
                                         FileAccess.ReadWrite, FileShare.None)) {
            var listener = new Listener();
            File.WriteAllText("ready", "yes");
            Application.Run();
            listener.DestroyHandle();
        }
    }
}
