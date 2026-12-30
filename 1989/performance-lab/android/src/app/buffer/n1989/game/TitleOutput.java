package app.buffer.n1989.game;

/** UI-thread handoff for the optional external display. A SurfaceTexture merely
 * existing (or replaying its cached buffer) doesn't mean Unity can service input. */
final class TitleOutput {
    enum Action { NONE, CHECK_SCENE, PRESENTED }
    private enum Phase { NATIVE, WARMING, QUEUED, QUESTION, ANSWER, LIVE }
    private Phase phase=Phase.NATIVE;
    private boolean checkScene;
    long first, asked, last;

    static boolean mayAttach(boolean branchConfirmed, boolean resumed, boolean windowFocused) {
        return branchConfirmed && resumed && windowFocused;
    }
    void begin(boolean checkTitle) {
        checkScene=checkTitle;first=asked=last=0;phase=Phase.WARMING;
    }
    void lost(){phase=Phase.NATIVE;first=asked=last=0;}
    boolean live(){return phase==Phase.LIVE;}
    boolean send(){
        if(phase!=Phase.QUEUED)return false;
        asked=last;phase=Phase.QUESTION;return true;
    }
    void replied(){if(phase==Phase.QUESTION)phase=Phase.ANSWER;}
    Action buffer(long stamp){
        if(phase==Phase.NATIVE || live() || stamp<=0 || stamp==last)return Action.NONE;
        if(last==0 || stamp<last){phase=Phase.WARMING;asked=0;first=last=stamp;return Action.NONE;}
        last=stamp;
        // A resize can lose the question even while new buffers keep arriving.
        // Ask again only on advancing producer time. No buffer or deadline
        // without a scene reply can ever complete the initial handoff.
        if(phase==Phase.QUEUED || (phase==Phase.QUESTION && stamp-asked<1_000_000_000L))return Action.NONE;
        if(phase==Phase.QUESTION || (phase==Phase.WARMING && checkScene)){
            phase=Phase.QUEUED;return Action.CHECK_SCENE;
        }
        phase=Phase.LIVE;return Action.PRESENTED;
    }
}
