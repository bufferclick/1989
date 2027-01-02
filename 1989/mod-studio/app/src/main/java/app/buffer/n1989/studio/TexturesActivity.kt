package app.buffer.n1989.studio

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/** Only the chooser body scrolls. Close stays reachable in the game's landscape
 * window, including on a short display or at a larger accessibility font size. */
class TexturesActivity : Activity(){
    private lateinit var profile:String
    private lateinit var info:TextView
    private val actions=mutableListOf<Button>()

    override fun onCreate(state:Bundle?){
        super.onCreate(state)
        val url=intent.data
        profile=if(intent.action==Intent.ACTION_VIEW){
            if(url?.scheme!="roto1989" || url.host!=packageName || url.path!="/textures"){finish();return}
            url.getQueryParameter("profile").orEmpty()
        }else intent.getStringExtra("profile").orEmpty()
        if(!BetterLayout.validScope(profile)){finish();return}
        val dm=resources.displayMetrics
        fun dp(n:Int)=(n*dm.density+.5f).toInt()
        val panel=LinearLayout(this).apply {
            orientation=LinearLayout.VERTICAL;setPadding(dp(16),dp(10),dp(16),dp(8));gravity=Gravity.CENTER_HORIZONTAL
        }
        panel.addView(TextView(this).apply{text="TEXTURES";textSize=24f;typeface=Typeface.SERIF;gravity=Gravity.CENTER},-1,-2)
        val scroll=ScrollView(this);val body=LinearLayout(this).apply {orientation=LinearLayout.VERTICAL}
        info=TextView(this).apply{textSize=16f;setPadding(0,dp(4),0,dp(6));accessibilityLiveRegion=android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE}
        panel.addView(info,-1,-2);info.text=if(SkinProfile.current(this,profile)==null)"Original Granny visual" else if(SkinProfile.needsSource(this,profile))"Your previous visual is still selected. Choose the original GLB once more to apply the updated fit and painted surface." else "Custom Granny visual selected"
        scroll.addView(body);panel.addView(scroll,LinearLayout.LayoutParams(-1,0,1f))
        fun button(name:String,tap:()->Unit)=Button(this).also { b->
            b.text=name;b.isAllCaps=false;b.setOnClickListener{tap()};actions.add(b)
        }
        body.addView(button("Choose GLB in Files"){
            runCatching{startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE),1)}
                .onFailure{info.text="Android Files is unavailable."}
        })
        body.addView(button("Restore original"){
            AlertDialog.Builder(this).setMessage("Use the original visual on the next sign?").setNegativeButton("Cancel",null)
                .setPositiveButton("Restore"){_,_->runCatching{SkinProfile.restore(this,profile)}
                    .onSuccess{info.text="Original selected. Sign and install to apply."}
                    .onFailure{info.text="Could not restore the original selection."}}.show()
        })
        body.addView(TextView(this).apply{text="Choose a neutral-pose GLB with embedded colours. Humanoid rigs can keep their weights; static meshes get estimated weights and may bend poorly. Granny keeps her motion and hitbox. A motion-only FBX isn't a character. Sign and install to apply."})
        val footer=LinearLayout(this);panel.addView(footer,-1,-2)
        footer.addView(button("Close"){finish()},LinearLayout.LayoutParams(0,-2,1f))
        footer.addView(button("Return to 1989"){
            startActivity(playerHomeIntent(this));finish()
        },LinearLayout.LayoutParams(0,-2,1.5f))
        setContentView(panel);window.setGravity(Gravity.CENTER)
        window.setLayout(minOf(dp(470),(dm.widthPixels*.90f).toInt()),minOf(dp(338),(dm.heightPixels*.90f).toInt()))
        setFinishOnTouchOutside(true)
    }
    @Deprecated("Android Files") override fun onActivityResult(request:Int,result:Int,data:Intent?){
        super.onActivityResult(request,result,data);if(request!=1)return
        val uri=data?.data
        if(result!=RESULT_OK || uri?.scheme!="content"){info.text="Cancelled. Your previous visual is unchanged.";return}
        actions.filter{it.text!="Close"}.forEach{it.isEnabled=false};info.text="Optimizing the model for Granny…"
        val c=applicationContext
        Thread({
            val selected=runCatching{SkinProfile.select(c,profile,requireNotNull(c.contentResolver.openInputStream(uri)))}
            runOnUiThread{if(!isDestroyed && !isFinishing){
                actions.forEach{it.isEnabled=true}
                info.text=selected.fold({"Selected ${it.inputVertices} vertices, ${it.inputTriangles} triangles → game mesh ${it.count} vertices, ${it.triangles} triangles. Sign and install to apply."},
                    {"File not accepted. ${it.localizedMessage ?: "Use a compatible rigged GLB"}. Your previous visual is unchanged."})
            }}
        },"1989 skin import").start()
    }
}
