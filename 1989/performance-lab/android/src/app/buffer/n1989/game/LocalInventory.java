package app.buffer.n1989.game;

import android.content.SharedPreferences;

/** The 50 non-default InventorySkins toggles and the 12 local coin-shop cards in
 * the supported 1.3.3 title. No key comes from a pack. The five Default toggles
 * are free. Never change the equipped colour (Colored_*), Coins, achievement,
 * online inventory, a purchase receipt, or data belonging to another app. */
final class LocalInventory {
    static final String SLOT="overlay/inventory/unlock.json";
    private static final String[] ITEMS={"WPKey","CarKey","Screwdriver","ChainCutter","Pliers"};
    private static final String[] COLOURS={"Rainbow","Pink","Purple","Red","Yellow","Orange","Green","Blue","Grey","Brown"};
    private static final String[] SHOP={"GRANDPA","SH","EXTRAS","NM","CC","CH","VERC","TRAP","FLASH","IM","EXTRAPS","HO"};

    static int apply(SharedPreferences game, boolean colours, boolean shop) {
        if(game==null || !(colours||shop))return -1;
        SharedPreferences.Editor edit=game.edit();int added=0;
        // Only the int value used by the game's own offline toggle is accepted.
        // A different store/type is not a reason to overwrite player data.
        try {
            if(colours)for(String item:ITEMS)for(String colour:COLOURS){String key=colour+"_"+item;
                if(game.getInt(key,0)==0){edit.putInt(key,1);added++;}}
            if(shop)for(String item:SHOP){String key=item+"_BOUGHT";
                if(game.getInt(key,0)==0){edit.putInt(key,1);added++;}}
        }catch(ClassCastException incompatible){return -1;}
        return added==0 || edit.commit()?added:-1;
    }
    private LocalInventory(){}
}
