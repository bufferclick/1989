package app.buffer.n1989;
import android.os.ParcelFileDescriptor;
interface IStager {
    void destroy() = 16777114;
    long stage(in ParcelFileDescriptor source, in ParcelFileDescriptor destination) = 1;
}
