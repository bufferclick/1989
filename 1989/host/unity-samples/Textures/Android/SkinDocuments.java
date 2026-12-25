package app.buffer.roto;

import android.app.Activity;
import android.app.Fragment;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import com.unity3d.player.UnityPlayer;

/** Android source plugin for an editable Unity project. Only a user-picked document;
 * no network, arbitrary path, external-storage permission or exported component. */
@SuppressWarnings("deprecation")
public final class SkinDocuments extends Fragment {
    private static final String TAG="1989.skin.picker";
    public static String picked(Activity a){return new File(a.getCacheDir(),"1989-picked-skin.glb").getAbsolutePath();}
    public static void pick(Activity a){a.runOnUiThread(()->{
        if(a.isFinishing()||a.isDestroyed()||a.getFragmentManager().findFragmentByTag(TAG)!=null)return;
        a.getFragmentManager().beginTransaction().add(new SkinDocuments(),TAG).commit();
    });}
    @Override public void onCreate(Bundle state){super.onCreate(state);setRetainInstance(true);
        if(state==null)try{startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),7);}
        catch(RuntimeException e){end("File picker unavailable");}}
    @Override public void onActivityResult(int request,int result,Intent intent){
        if(request!=7)return;Activity a=getActivity();Uri uri=intent==null?null:intent.getData();
        if(result!=Activity.RESULT_OK||uri==null||!"content".equals(uri.getScheme())||a==null){end("Cancelled");return;}
        new Thread(()->{File tmp=null;String message="Selected";try{
            File dir=a.getCacheDir();tmp=File.createTempFile("picked-skin-",".tmp",dir);
            try(InputStream in=a.getContentResolver().openInputStream(uri);OutputStream out=new FileOutputStream(tmp)){
                if(in==null)throw new IOException();int n,total=0;byte[] buffer=new byte[16384];while((n=in.read(buffer))!=-1){if(n==0||(total+=n)>8*1024*1024)throw new IOException();out.write(buffer,0,n);}if(total<32)throw new IOException();}
            Files.move(tmp.toPath(),new File(dir,"1989-picked-skin.glb").toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
        }catch(IOException|RuntimeException invalid){message="Could not read that GLB (8 MiB maximum)";}finally{if(tmp!=null)tmp.delete();}
        final String note=message;a.runOnUiThread(()->end(note));},"Chosen skin document").start();
    }
    private void end(String message){UnityPlayer.UnitySendMessage("1989 Textures","OnSkinDocument",message);
        if(isAdded())getFragmentManager().beginTransaction().remove(this).commitAllowingStateLoss();}
}
