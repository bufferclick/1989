package app.buffer.n1989.game;

public final class ProducerWindowTest {
    private static void none(double v){if(!Double.isNaN(v))throw new AssertionError(v);}
    private static void equal(double a,double b){if(Math.abs(a-b)>1e-7 || !Double.isFinite(a))throw new AssertionError(a);}
    public static void main(String[] args){
        ProducerWindow w=new ProducerWindow();long start=1_000_000_000L;
        none(w.sample(100,start));none(w.sample(100,start+800_000_000L));none(w.sample(100,start+1_600_000_000L));
        equal(w.sample(101,start+2_400_000_000L),2400); // <1 FPS, still a real measurement
        equal(w.sample(105,start+3_200_000_000L),200);none(w.sample(105,start+8_000_000_000L));
        if(!w.stale(start+8_000_000_000L))throw new AssertionError();
        none(w.sample(-1,start+8_000_000_001L));none(w.sample(7,start+9_000_000_000L));
        none(w.sample(1,start+9_100_000_000L));equal(w.sample(2,start+9_200_000_000L),100);
    }
}
