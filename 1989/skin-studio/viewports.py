"""Normalized Unity camera rectangles used ONLY by the disposable Android check.
The overview shows the entire dressed actor. The second camera frames the upper
spine through the shoulders from stock joints, not a crop chosen per screenshot.
"""
VIEWS={'overview':(.67,.43,.30,.50), 'upperBody':(.25,.68,.39,.24)}
CAMERAS={'overview':'Disposable live visual camera', 'upperBody':'Disposable upper body camera'}


def pixel_box(view,width,height):
    x,y,w,h=VIEWS[view]
    return (round(x*width)+3,round((1-y-h)*height)+3,round((x+w)*width)-3,round((1-y)*height)-3)
