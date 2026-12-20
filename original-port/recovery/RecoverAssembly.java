// Decompile one shard of distinct, mapped entry points. Do not run the game.
//@category Unity
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.zip.GZIPOutputStream;

public class RecoverAssembly extends GhidraScript {
    private Address addr(String rva) { return currentProgram.getImageBase().add(Long.parseLong(rva, 16)); }
    private String label(String s, String rva) { return s.replaceAll("[^A-Za-z0-9_]", "_") + "_" + rva; }

    public void run() throws Exception {
        String[] args = getScriptArgs();
        Path plan = Paths.get(args[0]), out = Paths.get(args[1]);
        for (String line : Files.readAllLines(plan.resolve("symbols.tsv"))) {
            String[] v = line.split("\t");
            createLabel(addr(v[0]), label(v[1], v[0]), true);
        }
        DecompInterface dc = new DecompInterface();
        if (!dc.openProgram(currentProgram)) throw new IOException(dc.getLastMessage());
        int ok = 0, count = 0;
        try (BufferedWriter body = new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(
                    Files.newOutputStream(out.resolve("bodies.c.gz"))), StandardCharsets.UTF_8));
             BufferedWriter ledger = Files.newBufferedWriter(out.resolve("entries.tsv"))) {
            for (String line : Files.readAllLines(plan.resolve("functions.tsv"))) {
                monitor.checkCancelled();
                String[] v = line.split("\t");
                Address start = addr(v[0]); long span = Long.parseLong(v[1], 16);
                AddressSet range = new AddressSet(start, start.add(span - 1));
                String status, message = "";
                try {
                    new DisassembleCommand(start, range, true).applyTo(currentProgram, monitor);
                    Function f = getFunctionAt(start);
                    if (f == null) f = createFunction(start, label(v[2], v[0]));
                    if (f == null) status = "no-function";
                    else {
                        f.setName(label(v[2], v[0]), SourceType.USER_DEFINED);
                        DecompileResults r = dc.decompileFunction(f, span > 16384 ? 120 : 25, monitor);
                        if (r.decompileCompleted() && r.getDecompiledFunction() != null) {
                            String text = r.getDecompiledFunction().getC();
                            status = text.contains("WARNING:") ? "pseudocode-warning" : "pseudocode";
                            body.write("\n/* PC RVA 0x" + v[0] + " | " + v[2] + " | analysis window: " + span + " */\n");
                            body.write(text); body.newLine(); ok++;
                        } else { status = "no-pseudocode"; message = r.getErrorMessage(); }
                    }
                } catch (Exception e) {
                    monitor.checkCancelled();
                    status = "error"; message = e.toString();
                }
                ledger.write(v[0] + "\t" + status + "\t" + String.valueOf(message).replaceAll("[\\r\\n\\t]", " ") + "\n");
                count++;
            }
        } finally { dc.dispose(); }
        println("ORIGINAL_ENTRIES=" + ok + "/" + count);
    }
}
