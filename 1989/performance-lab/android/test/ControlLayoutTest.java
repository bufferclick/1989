package app.buffer.n1989.game;

import java.util.HashMap;
import java.util.Map;

/** Policy regression, not a claim that the stock game awarded an achievement. */
public final class ControlLayoutTest {
    public static void main(String[] args) {
        Map<String,Object> data=new HashMap<>();
        data.put("Coins",995);data.put("shop/grandpa",true);data.put("achievements/escape",1);
        data.put("JumpSensitivity",.76f);data.put("Visuals", "custom");data.put("QuestX",15);
        data.put("JoystickScale",1.25f);data.put("MainXEnabled",true);data.put("CustomizedJoystickScale",.8f);data.put("CustomizedVisuals",true);
        Map<String,Object> progress=new HashMap<>(data);
        for(String name : new String[]{"Crouch", "Drop", "Use", "Settings", "Joystick", "Main"}){
            data.put("Customized"+name,1);data.put(name+"X",12f);data.put(name+"Y",23f);
        }
        assert ControlLayout.onNewSign("a", "", data::remove);
        assert progress.equals(data);
        data.put("CustomizedJoystick",1);data.put("JoystickX",48f);data.put("achievements/second-escape",2);data.put("Coins",1001);
        assert !ControlLayout.onNewSign("a","a",data::remove) && data.containsKey("JoystickX") && data.containsKey("CustomizedJoystick");
        assert !ControlLayout.onNewSign("","a",data::remove) && data.containsKey("JoystickX") && data.containsKey("CustomizedJoystick");
        assert ControlLayout.onNewSign("b","a",data::remove);
        progress.put("achievements/second-escape",2);progress.put("Coins",1001);
        assert progress.equals(data);
        System.out.println("Only the six custom-layout selectors and their twelve axes reset between generations; other progress survives.");
    }
}
