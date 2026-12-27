package app.buffer.n1989.studio

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.os.Bundle
import android.graphics.Typeface
import android.view.Gravity
import android.widget.*

class TexturesActivity : Activity(){
    private lateinit var profile:String;private lateinit var info:TextView;private lateinit var column:LinearLayout
    private var busy=false
    override fun onCreate(state:Bundle?){super.onCreate(state);val url=intent.data
        profile=if(intent.action==Intent.ACTION_VIEW){if(url?.scheme!="roto1989"||url.host!=packageName||url.path!="/textures"){finish();return};url.getQueryParameter("profile").orEmpty()}else intent.getStringExtra("profile").orEmpty()
        if(!BetterLayout.validScope(profile)){finish();return};val pad=(20*resources.displayMetrics.density).toInt();column=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(pad,pad,pad,pad);gravity=Gravity.CENTER_HORIZONTAL};val scroll=ScrollView(this);scroll.addView(column);setContentView(scroll)
        window.setGravity(Gravity.CENTER);window.setLayout(minOf((470*resources.displayMetrics.density).toInt(),(resources.displayMetrics.widthPixels*.90f).toInt()),android.view.ViewGroup.LayoutParams.WRAP_CONTENT)
        setFinishOnTouchOutside(true)
        column.addView(TextView(this).apply{text="TEXTURES";textSize=26f;typeface=Typeface.SERIF});info=TextView(this).apply{textSize=16f;setPadding(0,pad/2,0,pad/2)};column.addView(info)
        info.text=if(SkinProfile.current(this,profile)==null)"Original Granny visual" else "Custom Granny visual selected"
        column.addView(TextView(this).apply{text="Choose a rigged GLB for living Granny. Use one indexed mesh on the original rig, up to 64 MiB. Larger meshes are simplified on this device, keeping the original skeleton, animations and hitbox. Sign and install the game again to apply."})
        fun action(name:String,f:()->Unit){column.addView(Button(this).apply{text=name;isAllCaps=false;setOnClickListener{if(!busy)f()}})}
        action("Choose GLB in Files"){runCatching{startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE),1)}.onFailure{info.text="Android Files is unavailable."}}
        action("Restore original"){AlertDialog.Builder(this).setMessage("Use the original visual on the next sign?").setNegativeButton("Cancel",null).setPositiveButton("Restore"){_,_->runCatching{SkinProfile.restore(this,profile)}.onSuccess{info.text="Original selected. Sign and install to apply."}.onFailure{info.text="Could not restore the original selection."}}.show()}
        action("Close"){finish()}
        action("Return to 1989"){startActivity(Intent(this,ModStudio::class.java).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP));finish()}
    }
    @Deprecated("Android Files") override fun onActivityResult(request:Int,result:Int,data:Intent?){super.onActivityResult(request,result,data);if(request!=1)return;val uri=data?.data
        if(result!=RESULT_OK||uri?.scheme!="content"){info.text="Cancelled. Your previous visual is unchanged.";return};busy=true;info.text="Checking the visual against Granny’s rig…";val c=applicationContext
        Thread{val selected=runCatching{SkinProfile.select(c,profile,requireNotNull(contentResolver.openInputStream(uri)))};runOnUiThread{if(!isDestroyed && !isFinishing){busy=false;info.text=selected.fold({"Selected ${it.inputVertices} vertices, ${it.inputTriangles} triangles → game mesh ${it.count} vertices, ${it.triangles} triangles. Sign and install to apply."},{"File not accepted. ${it.localizedMessage ?: "Use a compatible rigged GLB"}. Your previous visual is unchanged."})}}}.start()
    }
}
