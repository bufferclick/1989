package app.buffer.n1989

import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout

internal enum class Page(val label:String,val icon:Int) {
    LIBRARY("Library",R.drawable.ic_layers), SETUP("Setup",R.drawable.ic_tune), LINKS("Links",R.drawable.ic_link)
}

/** Stays mounted while the pages change, so the selection lozenge travels rather than flashing in place. */
internal class EditionNav(private val ui:EditionUi,selected:Page,private val choose:(Page)->Unit):FrameLayout(ui.ctx){
    private val tabs=ui.row(); private val indicator=View(context);private var current=selected
    init {
        background=ui.shape(EditionUi.panel,EditionUi.line,18);setPadding(ui.dp(4),ui.dp(4),ui.dp(4),ui.dp(4))
        indicator.background=ui.shape(EditionUi.paper,r=14);indicator.importantForAccessibility=IMPORTANT_FOR_ACCESSIBILITY_NO
        addView(indicator,LayoutParams(0,LayoutParams.MATCH_PARENT,Gravity.LEFT or Gravity.TOP))
        for(p in Page.values()){
            val b=Button(context).apply {
                isAllCaps=false;text=p.label;textSize=13f;typeface=ui.medium;includeFontPadding=false
                minWidth=0;minimumWidth=0;minHeight=ui.dp(51);minimumHeight=minHeight;gravity=Gravity.CENTER
                ui.pad(this,3,5);ui.surface(this,EditionUi.zero,r=14);contentDescription="${p.label} tab"
                compoundDrawablePadding=ui.dp(1);setOnClickListener{choose(p)};Motion.press(this)
            };tabs.addView(b,LinearLayout.LayoutParams(0,LinearLayout.LayoutParams.WRAP_CONTENT,1f))
        }
        addView(tabs,LayoutParams(LayoutParams.MATCH_PARENT,LayoutParams.WRAP_CONTENT));select(selected,false)
    }
    override fun onLayout(changed:Boolean,l:Int,t:Int,r:Int,b:Int){
        super.onLayout(changed,l,t,r,b);val child=tabs.getChildAt(current.ordinal)
        indicator.layout(paddingLeft,paddingTop,paddingLeft+child.width,height-paddingBottom)
        if(changed || !isLaidOut) indicator.translationX=child.left.toFloat()
    }
    fun select(next:Page,animate:Boolean){
        current=next
        for(p in Page.values()){
            val b=tabs.getChildAt(p.ordinal) as Button;val fg=if(next==p)EditionUi.ink else EditionUi.ash
            b.setCompoundDrawables(null,ui.icon(p.icon,18,fg),null,null);b.setTextColor(fg);b.isSelected=next==p
        }
        indicator.animate().cancel();val x=tabs.getChildAt(next.ordinal).left.toFloat()
        if(animate&&isLaidOut&&Motion.allowed())indicator.animate().translationX(x).setInterpolator(Motion.ease).setDuration(310).start() else indicator.translationX=x
    }
}
