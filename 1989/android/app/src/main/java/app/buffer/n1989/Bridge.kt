package app.buffer.n1989

import android.content.*
import android.content.pm.PackageManager
import android.os.IBinder
import android.os.ParcelFileDescriptor
import rikka.shizuku.Shizuku

// Explicitly bound, non-daemon user service. No paths, shell commands or network API.
class DescriptorStage:IStager.Stub() {
    override fun stage(source:ParcelFileDescriptor,destination:ParcelFileDescriptor):Long = ParcelFileDescriptor.AutoCloseInputStream(source).use { input -> ParcelFileDescriptor.AutoCloseOutputStream(destination).use { out -> PackageFormat.transfer(input,out,PackageFormat.MAX_ARCHIVE) } }
    override fun destroy() { kotlin.system.exitProcess(0) }
}
class Bridge(private val c:Context,private val changed:(String)->Unit) {
    @Volatile var stager:IStager?=null; private set
    private var bound=false;private var requested=false
    private val args=Shizuku.UserServiceArgs(ComponentName(c,DescriptorStage::class.java)).daemon(false).processNameSuffix("roto_stage").version(BuildConfig.VERSION_CODE)
    private val connection=object:ServiceConnection {
        override fun onServiceConnected(n:ComponentName?,b:IBinder?) {if(!bound)return;stager=IStager.Stub.asInterface(b);changed("Shizuku connected")}
        override fun onServiceDisconnected(n:ComponentName?) {stager=null;changed("Shizuku disconnected. Choose Standard or reconnect.")}
    }
    private val listener=Shizuku.OnRequestPermissionResultListener { code,result->if(code==1989 && requested){requested=false;if(result==PackageManager.PERMISSION_GRANTED)connect() else changed("Shizuku permission was not granted.")} }
    init { Shizuku.addRequestPermissionResultListener(listener) }
    fun connect() { try { if(!Shizuku.pingBinder() || Shizuku.isPreV11()) {changed("Start a supported Shizuku service first, or use Standard.");return}; if(Shizuku.checkSelfPermission()!=PackageManager.PERMISSION_GRANTED){requested=true;Shizuku.requestPermission(1989);return};if(bound)standard();bound=true;Shizuku.bindUserService(args,connection);changed("Connecting to Shizuku…") } catch(e:Exception){bound=false;stager=null;changed("Shizuku unavailable. Standard needs no service.")} }
    fun standard(){requested=false;if(bound)runCatching { Shizuku.unbindUserService(args,connection,true) };bound=false;stager=null}
    fun close(){standard();Shizuku.removeRequestPermissionResultListener(listener)}
}
