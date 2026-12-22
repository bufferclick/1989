package app.buffer.n1989

import android.app.Dialog
import android.graphics.Color
import android.graphics.drawable.ColorDrawable
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.Window
import android.view.WindowManager
import android.widget.*

/** An actual modal Window: Back/outside tap dismiss, accessibility focus is trapped by Android. */
internal class ActionSheet(private val ui:EditionUi,private val title:String,private val description:String,
                           private val label:String="OVERLAY ACTIONS") {
    private data class Choice(val text:String,val icon:Int,val click:()->Unit)
    private val choices=mutableListOf<Choice>()
    fun option(text:String,icon:Int,click:()->Unit):ActionSheet {choices+=Choice(text,icon,click);return this}
    fun show(){
        val d=Dialog(ui.ctx);d.requestWindowFeature(Window.FEATURE_NO_TITLE);d.setCancelable(true);d.setCanceledOnTouchOutside(true)
        val body=ui.col();body.background=ui.shape(EditionUi.panel,EditionUi.line,18);ui.pad(body,20,10,12)
        val handle=View(ui.ctx).apply{background=ui.shape(EditionUi.graphite,r=2);importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO}
        body.addView(handle,LinearLayout.LayoutParams(ui.dp(34),ui.dp(3)).apply{gravity=Gravity.CENTER_HORIZONTAL});ui.gap(body,17)
        ui.tag(body,label);ui.gap(body,4);ui.title(body,title,31);if(description.isNotBlank()){ui.gap(body,3);ui.body(body,description,14)};ui.gap(body,12)
        val scroll=ScrollView(ui.ctx).apply{isVerticalScrollBarEnabled=false};val actions=ui.col();scroll.addView(actions);body.addView(scroll,LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,ViewGroup.LayoutParams.WRAP_CONTENT,1f))
        choices.forEach{c->ui.rule(actions);ui.button(actions,c.text,iconRes=c.icon,left=true){d.dismiss();c.click()}.apply{ui.surface(this,EditionUi.panel,r=6);ui.pad(this,3,10)}}
        ui.gap(body,8);ui.button(body,"Cancel"){d.dismiss()};d.setContentView(body)
        val w=d.window!!;w.setBackgroundDrawable(ColorDrawable(Color.TRANSPARENT));w.setGravity(Gravity.BOTTOM);w.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND)
        w.attributes=w.attributes.apply{dimAmount=.57f;windowAnimations=if(Motion.allowed())R.style.EditionSheetMotion else 0}
        w.setLayout(minOf(ui.ctx.resources.displayMetrics.widthPixels,ui.dp(620)),ViewGroup.LayoutParams.WRAP_CONTENT);d.show()
        w.setLayout(minOf(ui.ctx.resources.displayMetrics.widthPixels,ui.dp(620)),ViewGroup.LayoutParams.WRAP_CONTENT)
    }
}
