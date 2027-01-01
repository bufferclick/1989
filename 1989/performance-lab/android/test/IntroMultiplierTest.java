package app.buffer.n1989.game;

public final class IntroMultiplierTest {
    public static void main(String[] args){
        for(String s:new String[]{"0", "-1", "20.000001", "NaN", "Infinity", "", "1.2.3", "2e-99"}){
            try{IntroMultiplier.parse(s);throw new AssertionError(s);}catch(NumberFormatException expected){}
        }
        for(String s:new String[]{"0.75"," .025 ","7,5","1","1.0000001","17.22222","19.999998","20.0"}){
            float n=IntroMultiplier.parse(s);if(IntroMultiplier.parse(IntroMultiplier.label(n))!=n || IntroMultiplier.argument(20f,n)!=n || IntroMultiplier.argument(20f/60,n)<=0)throw new AssertionError(s);
        }
    }
}
