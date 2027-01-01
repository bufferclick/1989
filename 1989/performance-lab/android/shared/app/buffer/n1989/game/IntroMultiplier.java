package app.buffer.n1989.game;

import java.math.BigDecimal;

/** The editor and signer share one range and a round-trippable value. TimeScale
 * and its fixed step are Unity floats. Never sign a zero/underflowed step. */
public final class IntroMultiplier {
    private IntroMultiplier(){}
    public static boolean valid(float v){return v<=20f && v/60f>=Float.MIN_NORMAL;}
    public static float parse(String text){
        String s=text.trim().replace(',','.');
        if(s.length()>64 || !s.matches("(?:[0-9]+(?:\\.[0-9]*)?|\\.[0-9]+)"))throw new NumberFormatException();
        BigDecimal n=new BigDecimal(s);float v=n.floatValue();
        if(n.compareTo(BigDecimal.valueOf(20))>0 || !valid(v))throw new NumberFormatException();
        return v;
    }
    public static String label(float v){if(!valid(v))throw new IllegalArgumentException();return new BigDecimal(Float.toString(v)).stripTrailingZeros().toPlainString();}
    public static float argument(float atTwenty,float speed){
        if(!(atTwenty>0 && atTwenty<=20f) || !valid(speed))throw new IllegalArgumentException();
        return (float)((double)atTwenty*speed/20d);
    }
}
