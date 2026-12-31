package app.buffer.n1989.game;

import static app.buffer.n1989.game.NativeTitle.Query.*;

public final class NativeTitleTest {
    static void check(boolean ok){if(!ok)throw new AssertionError();}
    public static void main(String[] args){
        NativeTitle t=new NativeTitle();
        check(t.poll(-1,0)==NONE && !t.accept(LOCATE,-1));
        // A valid Android Surface alone must never post to a nonexistent receiver.
        check(t.poll(2,0)==NONE && t.poll(2,8000)==NONE && !t.accept(LOCATE,2));
        check(t.announce() && !t.announce());
        check(!t.accept(LOCATE,2) && !t.accept(CONFIRM,2) && !t.confirmed(2));
        // Even after the listener starts, time/retries aren't evidence of Play.
        check(t.poll(2,0)==LOCATE && t.poll(2,200)==NONE && t.poll(2,500)==LOCATE);
        check(!t.accept(CONFIRM,2) && t.poll(2,50000)==LOCATE && t.accept(LOCATE,2));
        check(!t.accept(LOCATE,2) && !t.accept(CONFIRM,2));
        check(t.poll(2,50005)==CONFIRM && !t.accept(CONFIRM,3));
        // Replacement surface or lost window focus starts over, not at Confirm.
        check(t.poll(3,50010)==LOCATE && !t.accept(CONFIRM,3));
        check(t.accept(LOCATE,3) && t.poll(3,50011)==CONFIRM);t.lost();
        check(!t.accept(CONFIRM,3) && t.poll(3,50013)==LOCATE && t.accept(LOCATE,3));
        check(!t.confirmed(3) && t.poll(3,50014)==CONFIRM && t.accept(CONFIRM,3));
        check(t.confirmed(3) && !t.confirmed(-1) && !t.confirmed(4));
        check(t.poll(3,90000)==NONE && !t.accept(CONFIRM,3));
        t.lost();check(!t.confirmed(3));
    }
}
