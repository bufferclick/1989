package app.buffer.n1989.game;

import static app.buffer.n1989.game.TitleOutput.Action.*;

public final class TitleOutputTest {
    static void check(boolean value){if(!value)throw new AssertionError();}
    public static void main(String[] args){
        for(int i=0;i<8;i++)check(TitleOutput.mayAttach((i&1)!=0,(i&2)!=0,(i&4)!=0)==(i==7));
        TitleOutput t=new TitleOutput();check(t.buffer(10)==NONE);t.begin(true);
        t.replied();check(t.buffer(0)==NONE && t.buffer(10)==NONE && t.buffer(10)==NONE);
        check(t.buffer(20)==CHECK_SCENE && t.buffer(30)==NONE && !t.live());
        t.replied();check(t.buffer(31)==NONE); // still queued, no send from a draw callback
        check(t.send() && !t.send());t.replied();check(t.buffer(31)==NONE && t.buffer(40)==PRESENTED && t.live());
        check(t.first==10 && t.asked==31 && t.last==40 && t.buffer(50)==NONE);
        t.lost();t.replied();check(!t.live() && t.buffer(60)==NONE);
        t.begin(true);check(t.buffer(7)==NONE && t.buffer(8)==CHECK_SCENE);
        // A replacement surface may restart its clock; stale acknowledgements don't count.
        check(t.buffer(2)==NONE);t.replied();check(t.buffer(3)==CHECK_SCENE && !t.live());
        check(t.send() && t.buffer(1_000_000_002L)==NONE && t.buffer(1_000_000_003L)==CHECK_SCENE);
        check(!t.live() && t.send()); // a timeout can ask again; it cannot finish
        t.begin(true);t.replied();check(t.buffer(900)==NONE && t.buffer(901)==CHECK_SCENE && !t.live());
        t.lost();check(!t.send()); // focus/surface lost before posted question
        // A later surface in an already-verified gameplay session needn't ask
        // a title-only receiver that no longer exists in the house scene.
        t.lost();t.begin(false);check(t.buffer(10)==NONE && t.buffer(10)==NONE && t.buffer(12)==PRESENTED);
    }
}
