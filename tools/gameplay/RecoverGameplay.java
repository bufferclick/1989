// Ghidra headless post-script. Decompile selected gameplay methods of the
// original Windows GameAssembly in-place; never launch or patch the player.
//@category Unity
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.zip.GZIPOutputStream;
import java.io.*;
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;

public class RecoverGameplay extends GhidraScript {
    private Address at(String rva) {return currentProgram.getImageBase().add(Long.parseLong(rva,16));}
    private String label(String original, String rva) {return original.replaceAll("[^A-Za-z0-9_]","_")+"_"+rva;}
    public void run() throws Exception {
        String[] args=getScriptArgs(); Path work=Paths.get(args[0]);
        for(String row: Files.readAllLines(work.resolve("targets.tsv"))) {
            String[] v=row.split("\t");createLabel(at(v[0]),label(v[1],v[0]),true);
        }
        DecompInterface engine=new DecompInterface();
        if(!engine.openProgram(currentProgram)) throw new IOException(engine.getLastMessage());
        int ok=0,total=0;
        try(PrintWriter out=new PrintWriter(new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(Paths.get(args[1]))),StandardCharsets.UTF_8))) {
            for (String row:Files.readAllLines(work.resolve("selected.tsv"))) {
                String[] v=row.split("\t");Address adr=at(v[0]);long size=Long.parseLong(v[1],16);
                AddressSet range=new AddressSet(adr,adr.add(size-1));
                new DisassembleCommand(adr,range,true).applyTo(currentProgram,monitor);
                Function fn=getFunctionAt(adr);
                if(fn==null)fn=createFunction(adr,label(v[2],v[0]));
                total++;out.printf("\n/* %s | PC RVA 0x%s | %d bytes */\n",v[2],v[0],size);
                if(fn==null){out.println("/* not recovered: no function */");continue;}
                fn.setName(label(v[2],v[0]),SourceType.USER_DEFINED);
                // PickRay.Update contains the level's large interaction switch.
                // Use a larger budget only for this one gameplay method; a
                // timeout is not evidence about its item prerequisites.
                int seconds=v[2].equals("PickRay$$Update") ? 100 : 15;
                DecompileResults r=engine.decompileFunction(fn,seconds,monitor);
                if(r.decompileCompleted() && r.getDecompiledFunction()!=null) {out.println(r.getDecompiledFunction().getC());ok++;}
                else out.println("/* not recovered: "+r.getErrorMessage()+" */");
            }
        } finally {engine.dispose();}
        println("LEGACY_GAMEPLAY_BODIES="+ok+"/"+total);
    }
}
