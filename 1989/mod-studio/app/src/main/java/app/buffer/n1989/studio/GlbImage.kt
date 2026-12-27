package app.buffer.n1989.studio

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import java.io.InputStream
import java.nio.ByteBuffer

/** Read the embedded image from the mapped file; use decoder subsampling BEFORE
 * allocating pixels. File dimensions alone must never allocate a giant bitmap. */
internal fun glbPixels(bytes:ByteBuffer,tile:Int):IntArray {
    fun stream()=object:InputStream(){val b=bytes.duplicate();override fun read()=if(b.hasRemaining())b.get().toInt() and 255 else -1
        override fun read(dst:ByteArray,off:Int,len:Int):Int{if(len==0)return 0;val n=minOf(len,b.remaining());if(n==0)return -1;b.get(dst,off,n);return n}}
    val o=BitmapFactory.Options().apply{inJustDecodeBounds=true};BitmapFactory.decodeStream(stream(),null,o);need(o.outWidth>0 && o.outHeight>0 && o.outMimeType in setOf("image/png","image/jpeg","image/webp"),"Unsupported embedded diffuse image")
    o.inJustDecodeBounds=false;o.inSampleSize=1;while(maxOf(o.outWidth,o.outHeight)/o.inSampleSize>tile*2)o.inSampleSize*=2
    val img=requireNotNull(BitmapFactory.decodeStream(stream(),null,o)){"Could not decode the base colour image"};try{val scaled=Bitmap.createScaledBitmap(img,tile,tile,true);try{return IntArray(tile*tile).also{scaled.getPixels(it,0,tile,0,0,tile,tile)}}finally{if(scaled!==img)scaled.recycle()}}finally{img.recycle()}
}
