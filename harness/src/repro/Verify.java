package repro;

import algorithms.AlgorithmsManager;
import algorithms.Decoder;
import algorithms.Encoder;

import java.io.File;
import java.io.PrintWriter;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.file.Files;
import java.util.Locale;

/**
 * Losslessness and size check for the upstream compressors.
 *
 * For every dataset and method it encodes all values with the upstream Encoder,
 * decodes them with the upstream Decoder, and compares each decoded double with
 * the original under three notions of "lossless":
 *
 *   bit_exact       identical 64-bit IEEE 754 word (what the paper's problem
 *                   statement promises: "exact recovery of omega_i")
 *   decimal_exact   decoded value rounds to exactly the original decimal string
 *                   (the "precision-exact" notion used by FLEA / Beyond Compression)
 *   harness_ok      the check in the authors' DecompBuilder:
 *                   |v - dec| < 10^-(decimal places), skipped for >= 13 places
 *
 * It also compares the bit count the encoder reports (used for ACB in the paper)
 * with the size of the file the encoder actually wrote.
 *
 * Usage: Verify <datasets_dir> <tmp_dir> <out_csv> <prefix|skip-empty> <method...>
 *   prefix      read rows until the first unparsable one, exactly like the
 *               authors' harness (which treats the parse error as end-of-file)
 *   skip-empty  drop empty rows and use the whole file
 */
public class Verify {

    public static void main(String[] args) throws Exception {
        File dataDir = new File(args[0]);
        File tmp = new File(args[1]);
        String outCsv = args[2];
        String mode = args[3];
        String[] methods = new String[args.length - 4];
        System.arraycopy(args, 4, methods, 0, methods.length);

        File[] files = dataDir.listFiles((d, n) -> n.endsWith(".csv"));
        java.util.Arrays.sort(files);
        try (PrintWriter out = new PrintWriter(outCsv)) {
            out.println("dataset,method,mode,n_values,n_encoded,encode_error,self_bits,file_bytes,"
                    + "acb_self,acb_file,n_bit_exact,n_decimal_exact,n_harness_ok,max_ulp_diff,"
                    + "first_bad_index,first_bad_original,first_bad_decoded,decode_error");
            for (File f : files) {
                String name = f.getName().substring(0, f.getName().length() - 4);
                Data.Series s = Data.load(f, mode);
                for (String m : methods) {
                    out.println(check(name, m, mode, s, tmp));
                    out.flush();
                }
            }
        }
    }

    static String check(String name, String method, String mode, Data.Series s, File tmp) {
        File dir = new File(tmp, method);
        dir.mkdirs();
        String path = new File(dir, name + ".bin").getPath();
        new File(path).delete();

        long selfBits = 0;
        int encoded = 0;
        String encErr = "";
        try {
            Encoder enc = AlgorithmsManager.getEncoder("double", method, path);
            try {
                for (double v : s.values) {
                    selfBits += enc.encode(v);
                    encoded++;
                }
                selfBits += enc.close();
            } catch (Throwable t) {
                encErr = t.getClass().getSimpleName();
            }
            enc.flush();
        } catch (Throwable t) {
            encErr = "init:" + t.getClass().getSimpleName();
        }
        long fileBytes = new File(path).length();

        long bitExact = 0, decExact = 0, harnessOk = 0, maxUlp = 0;
        int firstBad = -1;
        String firstOrig = "", firstDec = "", decErr = "";
        if (encoded > 0) {
            try {
                Decoder dec = AlgorithmsManager.getDecoder("double", method, path);
                for (int i = 0; i < encoded; i++) {
                    double v = s.values[i];
                    double d = dec.decodeDouble();
                    long a = Double.doubleToRawLongBits(v), b = Double.doubleToRawLongBits(d);
                    if (a == b) bitExact++;
                    else {
                        if (firstBad < 0) {
                            firstBad = i;
                            firstOrig = s.text[i];
                            firstDec = Double.toString(d);
                        }
                        if ((a ^ b) >= 0) maxUlp = Math.max(maxUlp, Math.abs(a - b)); // same sign
                        else maxUlp = Long.MAX_VALUE;
                    }
                    if (decimalExact(s.text[i], d)) decExact++;
                    if (harnessOk(v, d)) harnessOk++;
                }
            } catch (Throwable t) {
                decErr = t.getClass().getSimpleName();
            }
        }
        new File(path).delete();
        return String.format(Locale.ROOT, "%s,%s,%s,%d,%d,%s,%d,%d,%.4f,%.4f,%d,%d,%d,%d,%d,%s,%s,%s",
                name, method, mode, s.values.length, encoded, encErr, selfBits, fileBytes,
                encoded > 0 ? (double) selfBits / encoded : Double.NaN,
                encoded > 0 ? 8.0 * fileBytes / encoded : Double.NaN,
                bitExact, decExact, harnessOk, maxUlp, firstBad, firstOrig, firstDec, decErr);
    }

    /** decoded value, rounded to the number of decimals of the original text, equals the original. */
    static boolean decimalExact(String text, double d) {
        if (Double.isNaN(d) || Double.isInfinite(d)) return false;
        BigDecimal orig = new BigDecimal(text.trim());
        int scale = Math.max(orig.scale(), 0);
        return new BigDecimal(d).setScale(scale, RoundingMode.HALF_EVEN).compareTo(orig) == 0;
    }

    /** the exact check used by the authors' DecompBuilder.test_decompressDouble(). */
    private static final double[] EPS = new double[]{1, 1e-1, 1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9,
            1e-10, 1e-11, 1e-12, 1e-13, 1e-14, 1e-15, 1e-16, 1e-17, 1e-18, 1e-19, 1e-20, 1e-21, 1e-22, 1e-23};

    static boolean harnessOk(double v, double d) {
        String str = Double.toString(v);
        int idx = str.indexOf('.');
        int place = idx == -1 ? 0 : (str.length() - 1) - idx;
        if (place >= EPS.length) return true;
        return !(Math.abs(v - d) >= EPS[place] && place < 13);
    }
}
