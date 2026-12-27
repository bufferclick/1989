"""Match the offline unlock contract to every actual colour toggle / local store button.
The default toggle is free. A cloud key or an unused *_BOUGHT literal is not a shop card.
"""
from collections import Counter

def verify(report):
    items='WPKey CarKey Screwdriver ChainCutter Pliers'.split()
    colours='Brown Grey Blue Green Orange Yellow Red Purple Pink Rainbow'.split()
    options=report['inventoryOptions']
    assert len(options)==55 and Counter(v for _,_,v,_ in options)=={n:5 for n in range(11)}
    real={key for _,_,n,key in options if n>0};assert real=={f'{c}_{item}' for c in colours for item in items}
    for _,selection,n,key in options:
        if n:assert key==colours[n-1]+'_'+selection.removeprefix('Colored_')
    shop={m.removeprefix('AttemptBuy_') for _,m in report['coinOptions']};assert len(shop)==len(report['coinOptions'])==12
    assert shop==set('GR SH EX NM CC CH VERC TRAP FLASH IM EXTRAPS HO'.split())
    assert all({'GR':'GRANDPA','EX':'EXTRAS'}.get(s,s)+'_BOUGHT' in report['localChoices'] for s in shop)
    return {'defaultToggles':5,'ownableColours':len(real),'coinShopCards':len(shop)}
