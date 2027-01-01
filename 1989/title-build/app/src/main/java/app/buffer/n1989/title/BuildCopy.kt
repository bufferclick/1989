package app.buffer.n1989.title

import app.buffer.n1989.ApkIdentity
import app.buffer.n1989.BuildConfig
import android.content.Context
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import com.android.apksig.ApkSigner
import com.android.apksig.ApkVerifier
import org.json.JSONObject
import java.io.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.*
import java.security.cert.X509Certificate
import java.security.spec.ECGenParameterSpec
import java.util.zip.*
import javax.security.auth.x500.X500Principal

private const val SIZE = 301250979L
private const val CERT = "d3c47cabef7a88f5f80298d37e3579acc91aeb7b96755263cc21602e70d12211"
private const val ALIAS = "1989.user-title-build.v1"
private val signatureEntry=Regex("META-INF/(MANIFEST\\.MF|[^/]+\\.(SF|RSA|DSA|EC)|SIG-[^/]+)",RegexOption.IGNORE_CASE)

private fun identity(c:Context, file:File, pkg:String, cert:String) {
    val info=c.packageManager.getPackageArchiveInfo(file.path, ApkIdentity.flags) ?: error("Android could not read this APK.")
    require(info.packageName==pkg && info.versionName=="1.3.3" && ApkIdentity.code(info)==1L &&
            ApkIdentity.signers(info).singleOrNull()?.let{hash(it.toByteArray())}==cert) { "Android package or certificate mismatch." }
}
private fun signer():Pair<ApkSigner.SignerConfig,String> {
    val ks=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    if(!ks.containsAlias(ALIAS)) {
        val params=KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_SIGN or KeyProperties.PURPOSE_VERIFY)
            .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1")).setDigests(KeyProperties.DIGEST_SHA256)
            .setCertificateSubject(X500Principal("CN=Local 1989 Title Build")).build()
        KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC,"AndroidKeyStore").apply { initialize(params);generateKeyPair() }
    }
    val cert=ks.getCertificate(ALIAS) as X509Certificate
    return ApkSigner.SignerConfig.Builder("local-title",ks.getKey(ALIAS,null) as PrivateKey,listOf(cert)).build() to hash(cert.encoded)
}
private class Counting(val sink:OutputStream, private val dir:File):OutputStream(){var n=0L
    private var nextCheck=0L
    private fun room(){if(n>=nextCheck){requireRoom(dir.usableSpace,8L shl 20);nextCheck=n+(8L shl 20)}}
    override fun write(b:Int){room();sink.write(b);n++};override fun write(b:ByteArray,off:Int,len:Int){room();sink.write(b,off,len);n+=len};override fun close()=sink.close();override fun flush()=sink.flush()
}
private fun crc(bytes:ByteArray)=CRC32().apply { update(bytes) }.value

/** Implemented by the app, never deserialized from a pack. All non-resource entries pass through unchanged. */
internal interface GameCopyPlan {
    val packageId:String
    val editBundle:Boolean
    val extraAudio:Set<String> get()=emptySet()
    fun appendAudio(name:String,oldSize:Long,out:OutputStream):Unit=error("No custom audio selected")
    val extraImages:Set<String> get()=emptySet()
    // Optional fixed, app-built display adapter. Never an executable supplied by an imported pack.
    fun lettering(stock:ZipFile):ByteArray?=null
    fun presentation(stock:ZipFile):Map<String,ByteArray> = emptyMap()
    val gameConfig:ByteArray? get()=null
    val nativeCounter:Map<String,ByteArray> get()=emptyMap()
    val frameMeter:Pair<String,ByteArray>? get()=null
    fun resource(name:String,input:ByteArray):ByteArray
    fun bundle(input:InputStream,output:OutputStream)
}

// Reserve a separate namespace for new projects; never accept arbitrary installed app identities.
internal fun studioPackage(id:String)=id=="app.buffer.n1989.grannylegacy.modded" ||
    (id.length<=96 && id.matches(Regex("app[.]buffer[.]n1989[.]mods(?:[.][a-z][a-z0-9_]{0,30}){1,4}")))

/** Build from a private snapshot of the complete verified source. Never edit or install over the input. */
internal object BuildCopy {
    val basename="1989-Subtitle-1.3.3.apk"
    fun output(c:Context)=File(c.cacheDir,basename)

    private fun installed(c:Context, id:String):PackageInfo? {
        require(studioPackage(id))
        return try { c.packageManager.getPackageInfo(id,ApkIdentity.flags) }
            catch (_:PackageManager.NameNotFoundException) { null }
    }
    private fun signedHere(info:PackageInfo):Boolean {
        val ours=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }.getCertificate(ALIAS)?.encoded ?: return false
        return ApkIdentity.signers(info).singleOrNull()?.toByteArray()?.contentEquals(ours)==true
    }
    /** Absence is fine when installing, never when authenticating a running game. */
    fun otherGameSigner(c:Context, packageId:String)=installed(c,packageId)?.let { !signedHere(it) } ?: false
    fun localGame(c:Context, packageId:String)=installed(c,packageId)?.takeIf(::signedHere)
    fun run(c:Context, source:()->InputStream, line:String?, status:(String)->Unit):String {
        val scene=Scene(JSONObject(c.assets.open("profile.json").bufferedReader().use { it.readText() }))
        return build(c,source,object:GameCopyPlan {
            override val packageId=CUSTOM
            override val editBundle=line!=null
            override fun resource(name:String,input:ByteArray)=scene.renamed(name,input)
            override fun bundle(input:InputStream,output:OutputStream)=scene.write(input,output,requireNotNull(line))
        },status)
    }
    @Synchronized fun build(c:Context, source:()->InputStream, plan:GameCopyPlan, status:(String)->Unit):String {
        require((plan.packageId==CUSTOM || studioPackage(plan.packageId)) && plan.extraImages.all { it.startsWith("res/") && it.endsWith(".png") })
        // A process death can strand a large snapshot. Only reclaim this builder's private staging dirs.
        c.cacheDir.listFiles()?.filter { it.isDirectory && it.name.startsWith("title-build-") }?.forEach { it.deleteRecursively() }
        val stage=Files.createTempDirectory(c.cacheDir.toPath(),"title-build-").toFile()
        try {
            status("Checking the original game…")
            requireRoom(stage.usableSpace,SIZE)
            val input=File(stage,"source.apk");val digest=MessageDigest.getInstance("SHA-256")
            source().use { src -> DigestOutputStream(input.outputStream().buffered(),digest).use { dst ->
                val buf=ByteArray(128*1024);var total=0L
                while(true){val n=src.read(buf);if(n<0)break;total+=n;require(total<=SIZE){"Not the supported Mobile 1.3.3 APK."};dst.write(buf,0,n)}
                require(total==SIZE && hex(digest.digest())==STOCK_SHA){"Choose the original Mobile 1.3.3 APK. This file did not match."}
            } };identity(c,input,STOCK,CERT)
            val unsigned=File(stage,"edition.apk")
            status("Applying mods and packaging the game…")
            requireRoom(stage.usableSpace,SIZE) // baseline only; large selected tracks are checked as we stream.
            ZipFile(input).use { zip ->
                val bundle="assets/bin/Data/data.unity3d"
                val changed=plan.extraAudio+(if(plan.editBundle)setOf(bundle) else emptySet())
                require(plan.extraAudio.all { it in setOf("assets/bin/Data/sharedassets0.resource","assets/bin/Data/sharedassets1.resource") })
                for(name in changed)requireNotNull(zip.getEntry(name))
                val counter=Counting(unsigned.outputStream().buffered(128*1024),stage);ZipOutputStream(counter).use { out ->
                    for(e in zip.entries().asSequence()) {
                        if(signatureEntry.matches(e.name))continue // Build new archive; do not carry the source signer's endorsements.
                        val z=ZipEntry(e.name);z.time=1_577_836_800_000L;z.method=e.method
                        val data=if(e.name=="AndroidManifest.xml" || e.name=="resources.arsc" || e.name in plan.extraImages) zip.getInputStream(e).use { plan.resource(e.name,it.readBytes()) } else null
                        fun transform(dest:OutputStream){
                            zip.getInputStream(e).use { src->
                                if(e.name==bundle)plan.bundle(src,dest)
                                else {check(src.copyTo(dest,131072)==e.size);plan.appendAudio(e.name,e.size,dest)}
                            }
                        }
                        if(z.method==ZipEntry.STORED) {
                            val size=when{data!=null->StoredSize(data.size.toLong(),crc(data));e.name in changed->measureStored(::transform);else->StoredSize(e.size,e.crc)}
                            z.size=size.bytes;z.compressedSize=size.bytes;z.crc=size.crc
                            val boundary=if(z.name.startsWith("lib/") && z.name.endsWith(".so"))16384 else 4
                            val base=counter.n+30+z.name.toByteArray(Charsets.UTF_8).size
                            // ZIP extra ID 0xd935 contains the required alignment followed by padding.
                            val extra=ByteArray(6+((boundary-(base+6)%boundary)%boundary).toInt());ByteBuffer.wrap(extra).order(ByteOrder.LITTLE_ENDIAN)
                                .putShort(0xd935.toShort()).putShort((extra.size-4).toShort()).putShort(boundary.toShort());z.extra=extra
                        }
                        out.putNextEntry(z)
                        when{data!=null->out.write(data);e.name in changed->transform(out);else->zip.getInputStream(e).use{it.copyTo(out,131072)}};out.closeEntry()
                    }
                    plan.lettering(zip)?.let{bytes->val name="assets/1989-menu-face.bin";require(zip.getEntry(name)==null && bytes.size in 262145..524288);out.putNextEntry(ZipEntry(name));out.write(bytes);out.closeEntry()}
                    val art=plan.presentation(zip);require(art.size<=38)
                    for((leaf,bytes) in art){
                        require(leaf.matches(Regex("mod-(?:[0-9]|[12][0-9]|3[01])[.]png|pad-(?:Joystick|Settings|Crouch|Main|Drop|Use)[.]png")) && bytes.size in 1..262144)
                        val name="assets/1989-ui/$leaf";require(zip.getEntry(name)==null);out.putNextEntry(ZipEntry(name));out.write(bytes);out.closeEntry()
                    }
                    plan.gameConfig?.let { data ->
                        val name="assets/1989-game.properties";require(zip.getEntry(name)==null && data.size in 1..262144)
                        out.putNextEntry(ZipEntry(name));out.write(data);out.closeEntry()
                    }
                    for((abi,bytes) in plan.nativeCounter){
                        require(abi in setOf("arm64-v8a","armeabi-v7a") && bytes.size in 1024..32768 && zip.getEntry("lib/$abi/libunity.so")!=null)
                        val name="lib/$abi/libn1989frames.so";require(zip.getEntry(name)==null)
                        val z=ZipEntry(name);z.time=1_577_836_800_000L;z.method=ZipEntry.STORED;z.size=bytes.size.toLong();z.compressedSize=z.size;z.crc=crc(bytes)
                        val base=counter.n+30+name.length;val pad=ByteArray(6+((16384-(base+6)%16384)%16384).toInt());ByteBuffer.wrap(pad).order(ByteOrder.LITTLE_ENDIAN).putShort(0xd935.toShort()).putShort((pad.size-4).toShort()).putShort(16384);z.extra=pad
                        out.putNextEntry(z);out.write(bytes);out.closeEntry()
                    }
                    plan.frameMeter?.let { (member, bytes) ->
                        require(member.matches(Regex("classes[2-9][.]dex")) && zip.getEntry(member)==null) { "The built-in game host conflicts with a stock entry." }
                        require(bytes.size in 1024..BuildConfig.MAX_GAME_HOST_BYTES) { "The built-in game host is outside its packaging limit." }
                        out.putNextEntry(ZipEntry(member).also { it.time=1_577_836_800_000L });out.write(bytes);out.closeEntry()
                    }
                }
            };check(input.delete()) { "The private source snapshot could not be released." }
            status("Opening this installation’s game key…");val (config,cert)=signer()
            status("Signing with this device’s key…");requireRoom(stage.usableSpace,unsigned.length());val signed=File(stage,"verified.apk")
            ApkSigner.Builder(listOf(config)).setInputApk(unsigned).setOutputApk(signed).setMinSdkVersion(22)
                .setV1SigningEnabled(true).setV2SigningEnabled(true).setV3SigningEnabled(true).setV4SigningEnabled(false).build().sign()
            check(unsigned.delete()) { "The private unsigned copy could not be released." }
            status("Checking the signature and package…")
            // Keep checking the original V1 compatibility range even though a game
            // containing the newer host now declares API 26 in its manifest.
            val result=ApkVerifier.Builder(signed).setMinCheckedPlatformVersion(22).build().verify()
            require(result.isVerified && result.isVerifiedUsingV1Scheme && result.isVerifiedUsingV2Scheme && result.signerCertificates.singleOrNull()?.let{hash(it.encoded)}==cert){"Signed output did not verify."}
            identity(c,signed,plan.packageId,cert)
            Files.move(signed.toPath(),output(c).toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING)
            // Optional local CI diagnostic, after BOTH independent verification paths.
            // No URI, certificate, identifier, or user data is logged.
            if(android.util.Log.isLoggable("RotoSign",android.util.Log.DEBUG))
                android.util.Log.d("RotoSign","Verified game; heap bytes="+Runtime.getRuntime().maxMemory())
            return cert
        } finally { stage.deleteRecursively() }
    }
}
