package app.buffer.n1989.game;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Run without Android or game assets. A request is not an acknowledgement. */
public final class AuditionMuteTest {
    final List<Boolean> sent = new ArrayList<>();
    int starts;
    final AuditionMute mixer = new AuditionMute(sent::add, () -> starts++);
    static void check(boolean ok){if(!ok)throw new AssertionError();}
    void sent(Boolean... values){check(sent.equals(Arrays.asList(values)));}

    void replaceWhileMuting(){
        mixer.start();mixer.start();sent(true);check(starts==0 && !mixer.quiet());
        mixer.acknowledged(false);check(starts==0);
        mixer.acknowledged(true);check(starts==1 && mixer.quiet());
        mixer.start();check(starts==2);sent(true);
        mixer.stop();mixer.stop();sent(true,false);check(!mixer.quiet());
        mixer.acknowledged(false);check(!mixer.quiet() && starts==2);
    }
    void cancelAndStartWhileRestoring(){
        mixer.start();mixer.stop();mixer.start();sent(true,false);
        mixer.acknowledged(true);check(starts==0 && !mixer.quiet());
        mixer.acknowledged(false);sent(true,false,true);check(starts==0);
        mixer.acknowledged(true);check(starts==1 && mixer.quiet());
    }
    public static void main(String[] args){new AuditionMuteTest().replaceWhileMuting();new AuditionMuteTest().cancelAndStartWhileRestoring();}
}
