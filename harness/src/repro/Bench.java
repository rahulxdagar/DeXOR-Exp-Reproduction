package repro;

import algorithms.AlgorithmsManager;
import algorithms.Decoder;
import algorithms.Encoder;

import java.io.File;
import java.io.PrintWriter;
import java.util.Locale;

/**
 * Throughput benchmark for one compressor, following common micro-benchmark practice.
 * It differs from the authors' harness (Experiment.CompBuilder / DecompBuilder) only
 * in how time is measured:
 *
 *   - all values are parsed into a double[] before any timing (authors: same, per value)
 *   - must be run with patches/0002, so the encoder buffers its output in memory and the
 *     file is written in flush() and read in the Decoder constructor, both untimed
 *     (authors: the file is reopened every 1 KB inside the timed call)
 *   - one System.nanoTime() pair around the whole encode loop and the whole decode loop
 *     (authors: one pair around every single value)
 *   - `warmup` untimed repetitions to let the JIT compile the code, then `reps` timed
 *     repetitions (authors: one cold pass per dataset)
 *   - one JVM per method, so the JIT profile of one method cannot slow another
 *
 * Speed is reported in MB/s with 1 MB = 10^6 bytes of raw 8-byte doubles, as in the paper.
 *
 * Usage: Bench <datasets_dir> <tmp_dir> <out_csv> <warmup> <reps> <method>
 */
public class Bench {

    public static void main(String[] args) throws Exception {
        File dataDir = new File(args[0]);
        File tmp = new File(args[1]);
        String outCsv = args[2];
        int warmup = Integer.parseInt(args[3]);
        int reps = Integer.parseInt(args[4]);
        String method = args[5];
        tmp.mkdirs();

        File[] files = dataDir.listFiles((d, n) -> n.endsWith(".csv"));
        java.util.Arrays.sort(files);
        long sink = 0;
        try (PrintWriter out = new PrintWriter(outCsv)) {
            out.println("dataset,method,rep,n_values,comp_ns,decomp_ns,comp_MBps,decomp_MBps,status");
            for (File f : files) {
                String name = f.getName().substring(0, f.getName().length() - 4);
                double[] values = Data.load(f, "prefix").values;
                String path = new File(tmp, name + "." + method.toLowerCase()).getPath();
                for (int rep = 0; rep < warmup + reps; rep++) {
                    long compNs, decompNs;
                    try {
                        new File(path).delete();
                        Encoder enc = AlgorithmsManager.getEncoder("double", method, path);
                        long t0 = System.nanoTime();
                        for (double v : values) enc.encode(v);
                        enc.close();
                        long t1 = System.nanoTime();
                        enc.flush(); // writes the file: untimed
                        compNs = t1 - t0;

                        Decoder dec = AlgorithmsManager.getDecoder("double", method, path); // reads the file: untimed
                        long t2 = System.nanoTime();
                        for (int i = 0; i < values.length; i++) sink += Double.doubleToRawLongBits(dec.decodeDouble());
                        long t3 = System.nanoTime();
                        decompNs = t3 - t2;
                    } catch (Throwable t) {
                        out.printf(Locale.ROOT, "%s,%s,%d,%d,,,,,%s%n", name, method, rep - warmup, values.length,
                                "error:" + t.getClass().getSimpleName());
                        break;
                    }
                    if (rep >= warmup) {
                        double bytes = values.length * 8.0;
                        out.printf(Locale.ROOT, "%s,%s,%d,%d,%d,%d,%.3f,%.3f,ok%n", name, method, rep - warmup,
                                values.length, compNs, decompNs, bytes / compNs * 1e3, bytes / decompNs * 1e3);
                    }
                }
                new File(path).delete();
                out.flush();
            }
        }
        System.out.println(method + " done (checksum " + Long.toHexString(sink) + ")");
    }
}
