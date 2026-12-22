package app.buffer.n1989

import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.ViewTreeObserver
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

internal data class HostState(val pkg:String?,val matches:List<String>,val supports:Boolean=false)

/** The library is a keyed list, not a page that is destroyed/reinflated on every status callback. */
internal class StackPage(private val ui:EditionUi, val root:LinearLayout, private val setup:()->Unit,
                         private val installGame:()->Unit, private val manage:(String)->Unit) {
    private val sheet=ui.col();private val hostAction: Button
    private val metric:Counter;private val foot=ui.micro("",EditionUi.graphite)
    private val subtitle=ui.text("",13,EditionUi.graphite)
    private val divider=ui.row();private val count=ui.micro("",EditionUi.ash)
    private val rows=ui.col();private val holders=mutableMapOf<String,Row>()
    private var empty: View?=null;private var previousOrder=emptyList<String>()
    private val instructions=ui.text("",14,EditionUi.graphite)
    private val missingLink:Button
    init {
        sheet.background=ui.shape(EditionUi.paper,r=15);ui.pad(sheet,18,15);root.addView(sheet)
        val top=ui.row();sheet.addView(top);ui.tag(top,"INDEX CARD",EditionUi.graphite);ui.spring(top);ui.pill(top,"ROTO / 01",true)
        ui.gap(sheet,12)
        val hero=ui.row();hero.gravity=Gravity.BOTTOM;sheet.addView(hero)
        val heading=ui.col();hero.addView(heading,LinearLayout.LayoutParams(0,WRAP_CONTENT,1f))
        ui.title(heading,"Overlay stack",if(ui.ctx.resources.configuration.screenWidthDp<360)37 else 44,EditionUi.ink)
        ui.gap(heading,3);heading.addView(subtitle)
        ui.gap(hero,7);val metricView=ui.text("00",if(ui.ctx.resources.configuration.screenWidthDp<360)64 else 78,EditionUi.ink,ui.display)
        metricView.letterSpacing=-.045f;metric=Counter(metricView,ui);hero.addView(metricView)
        ui.gap(sheet,12);ui.rule(sheet,EditionUi.hair);ui.gap(sheet,4)
        val host=ui.row();sheet.addView(host)
        val g=ui.glyph(R.drawable.ic_sports_esports,EditionUi.ink,6);g.background=ui.shape(EditionUi.zero,EditionUi.hair,9)
        host.addView(g,ui.dp(33),ui.dp(33));ui.gap(host,9)
        val record=ui.col();host.addView(record,LinearLayout.LayoutParams(0,WRAP_CONTENT,1f));record.addView(ui.text("Granny: Legacy",15,EditionUi.ink,ui.medium));ui.gap(record,2);record.addView(foot)
        ui.gap(host,5);hostAction=ui.button(host,"Set up",primary=true,left=false,onClick=setup).apply {
            layoutParams=LinearLayout.LayoutParams(WRAP_CONTENT,WRAP_CONTENT);ui.surface(this,EditionUi.paper,EditionUi.graphite,9,true)
            textSize=13f;ui.pad(this,10,8);setCompoundDrawablesRelative(null,null,ui.icon(R.drawable.ic_arrow_forward,15,EditionUi.ink),null);compoundDrawablePadding=ui.dp(4)
        }
        ui.gap(sheet,4);sheet.addView(instructions)
        missingLink=ui.button(sheet,"Granny: Legacy",link=true,left=true,iconRes=R.drawable.ic_file_download,onClick=installGame)
        ui.gap(root,20);root.addView(divider);ui.tag(divider,"LOAD ORDER");ui.spring(divider);divider.addView(count);ui.gap(root,8);ui.rule(root)
        root.addView(rows)
    }
    val entranceTargets get()=listOf(sheet,divider,rows)
    fun bind(host:HostState,items:List<Library.Item>,busy:Boolean,animate:Boolean){
        metric.set(items.size,animate);val active=items.count{it.on}
        subtitle.text="$active enabled · ${32-items.size} free slots"
        foot.text=when{host.pkg==null && host.matches.isEmpty()->"NOT PAIRED";host.pkg==null->"FOUND · CONFIRM";host.supports->"PAIRED · API 1";else->"PAIRED · LOCAL"}
        val missing=host.pkg==null && host.matches.isEmpty()
        instructions.visibility=if(missing)View.VISIBLE else View.GONE
        instructions.text="granny legacy isn't installed, please install it at:"
        ui.pad(instructions,0,7,8)
        missingLink.visibility=if(missing)View.VISIBLE else View.GONE
        hostAction.text=if(host.pkg==null)"Set up" else "Setup";count.text="${ui.fmt(items.size)}  /  32"
        syncRows(items,busy,animate)
    }
    private fun emptyView():View {
        val box=ui.col();ui.pad(box,0,18,17)
        val r=ui.row();box.addView(r);val med=ui.glyph(R.drawable.ic_layers,EditionUi.paper,9);med.background=ui.shape(EditionUi.panel,EditionUi.line,11)
        r.addView(med,ui.dp(40),ui.dp(40));ui.gap(r,12);val copy=ui.col();r.addView(copy,LinearLayout.LayoutParams(0,WRAP_CONTENT,1f))
        copy.addView(ui.text("No overlays yet",19,EditionUi.white,ui.medium));ui.gap(copy,3);copy.addView(ui.text("Imports appear here in priority order.",14,EditionUi.ash));return box
    }
    private data class Row(val view:LinearLayout,val rank:TextView,val name:TextView,val by:TextView,val action:Button,var enabled:Boolean?=null)
    private fun newRow(id:String):Row {
        val outer=ui.col();val r=ui.row();outer.addView(r);ui.pad(r,0,13)
        val index=ui.text("",23,EditionUi.ash,ui.display);r.addView(index,ui.dp(33),WRAP_CONTENT)
        val labels=ui.col();r.addView(labels,LinearLayout.LayoutParams(0,WRAP_CONTENT,1f));val title=ui.text("",18,EditionUi.white,ui.medium);labels.addView(title);ui.gap(labels,4);val by=ui.text("",13,EditionUi.ash);labels.addView(by)
        ui.gap(r,6);val action=ui.button(r,"Manage overlay"){manage(id)}.apply {
            layoutParams=LinearLayout.LayoutParams(ui.dp(48),ui.dp(48));text="";contentDescription="Manage overlay"
            ui.surface(this,EditionUi.panel,EditionUi.line,12);val d=ui.icon(R.drawable.ic_more_horiz,20,EditionUi.white)
            setCompoundDrawables(null,d,null,null);ui.pad(this,0,14);tooltipText="Manage overlay"
        };ui.rule(outer);return Row(outer,index,title,by,action)
    }
    private var epoch=0
    private fun syncRows(items:List<Library.Item>,busy:Boolean,animate:Boolean){
        val ids=items.map{it.id};val structural=ids!=previousOrder;val token=if(structural) ++epoch else epoch
        val old=if(animate&&structural&&rows.isLaidOut) holders.mapValues{(_,r)->(r.view.top+r.view.translationY).toInt()} else emptyMap()
        val removed=holders.keys.filterNot{it in ids}
        if(animate&&structural) Motion.hideRemoved(rows,removed.mapNotNull{holders[it]?.view}+listOfNotNull(empty.takeIf{items.isNotEmpty()}))
        removed.forEach{id->holders.remove(id)?.let{rows.removeView(it.view)}}
        if(items.isEmpty()){
            if(empty==null){empty=emptyView().also{rows.addView(it);if(animate)Motion.enter(it,ui.dp(8).toFloat())}}
        }else{
            empty?.let{rows.removeView(it)};empty=null
            val added=mutableSetOf<String>()
            items.forEachIndexed{i,item->
                val holder=holders.getOrPut(item.id){added+=item.id;newRow(item.id)}
                if(rows.indexOfChild(holder.view)!=i){(holder.view.parent as? LinearLayout)?.removeView(holder.view);rows.addView(holder.view,i)}
                holder.rank.text=ui.fmt(i+1);holder.name.text=item.manifest.getString("title");holder.by.text="${if(item.on)"Enabled" else "Disabled"}  ·  ${item.manifest.getString("creator")}  /  ${item.manifest.getString("version")}"
                holder.action.isEnabled=!busy;holder.action.contentDescription="Manage overlay, ${holder.name.text}"
                if(holder.enabled!=item.on){holder.enabled=item.on;val a=if(item.on)1f else .58f;val block=holder.name.parent as LinearLayout;block.animate().cancel();if(animate&&Motion.allowed())block.animate().alpha(a).setDuration(200).start()else block.alpha=a}
            }
            if(structural&&animate&&Motion.allowed())rows.viewTreeObserver.addOnPreDrawListener(object:ViewTreeObserver.OnPreDrawListener{
                override fun onPreDraw():Boolean {if(rows.viewTreeObserver.isAlive)rows.viewTreeObserver.removeOnPreDrawListener(this)
                    if(epoch==token)ids.forEach{id->val v=holders[id]?.view?:return@forEach;val y=old[id];if(id in added)Motion.enter(v,ui.dp(17).toFloat())else if(y!=null)Motion.fromPreviousPosition(v,y-v.top)};return true}
            })
        };previousOrder=ids
    }
}
