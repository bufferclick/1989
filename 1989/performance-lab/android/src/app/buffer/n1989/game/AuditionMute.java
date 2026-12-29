package app.buffer.n1989.game;

/** UI-thread handshake with the fixed title mixer. A file descriptor being ready
 * doesn't mean that Unity has processed its asynchronous mute message. */
final class AuditionMute {
    interface Send {void set(boolean on);}
    private final Send send;private final Runnable onQuiet;
    private boolean wanted,confirmed;private Boolean pending;
    AuditionMute(Send send,Runnable onQuiet){this.send=send;this.onQuiet=onQuiet;}
    boolean quiet(){return wanted && confirmed && pending==null;}
    private void request(boolean value){pending=value;send.set(value);}
    void start(){wanted=true;advance();}
    void stop(){
        wanted=false;
        // Queue restoration even if the host is leaving/pausing before receiving
        // the mute acknowledgement. Unity processes both messages in order.
        if((confirmed || pending!=null) && !Boolean.FALSE.equals(pending))request(false);
    }
    void acknowledged(boolean value){if(pending==null||pending!=value)return;pending=null;confirmed=value;advance();}
    private void advance(){if(pending!=null)return;if(wanted!=confirmed)request(wanted);else if(wanted)onQuiet.run();}
}
