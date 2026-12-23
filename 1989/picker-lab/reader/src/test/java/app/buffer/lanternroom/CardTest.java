package app.buffer.lanternroom;
import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import org.junit.Test;
import static org.junit.Assert.*;
public class CardTest {
    final String valid="{\"schema\":1,\"subtitle\":\"Northern Light\",\"order\":[\"Cellar\",\"Loft\",\"Hall\"]}";
    Card read(String text)throws Exception{return Card.read(new ByteArrayInputStream(text.getBytes(StandardCharsets.UTF_8)));}
    @Test public void notFixedToExample()throws Exception{Card c=read(valid);assertEquals("Northern Light",c.subtitle);assertEquals("Cellar",c.order.get(0));assertEquals("Hall",Card.DEFAULT.order.get(0));}
    @Test public void rejectsUnsupportedData(){for(String s:new String[]{valid.replace(":1",":\"1\""),valid+"not a second card",valid.replace("Cellar","Loft"),valid.replace("Loft","Attic"),valid.replace("Northern Light"," "),valid.replace("Northern Light","A\\u202eB"),valid.replace("schema","s"),valid.replace("{","{\"extra\":true,")})assertThrows(Exception.class,()->read(s));}
    @Test public void strictUtf8AndSize(){for(byte[] b:new byte[][]{{(byte)0xc3,(byte)0x28},new byte[2049]})assertThrows(Exception.class,()->Card.read(new ByteArrayInputStream(b)));}
}
