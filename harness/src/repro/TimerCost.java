package repro;

/**
 * Cost and granularity of System.nanoTime() on this machine/JVM.
 *
 * The authors' harness calls System.nanoTime() twice around every single value, so the
 * cost of one call is added to the measured time of every value. Here we time
 * `n` back-to-back pairs (after a warm-up) and report the mean cost per call and the
 * smallest non-zero difference between two consecutive calls (the timer granularity).
 *
 * Usage: TimerCost [n=20000000]
 */
public class TimerCost {
    public static void main(String[] args) {
        int n = args.length > 0 ? Integer.parseInt(args[0]) : 20_000_000;
        long sink = 0;
        for (int i = 0; i < n; i++) sink += System.nanoTime(); // warm-up
        long minDelta = Long.MAX_VALUE;
        long zeroDeltas = 0;
        long t0 = System.nanoTime();
        for (int i = 0; i < n; i++) {
            long a = System.nanoTime();
            long b = System.nanoTime();
            long d = b - a;
            if (d == 0) zeroDeltas++;
            else if (d < minDelta) minDelta = d;
        }
        long t1 = System.nanoTime();
        double perCall = (t1 - t0) / (2.0 * n);
        System.out.printf("java=%s os=%s calls=%d ns_per_call=%.1f min_nonzero_delta_ns=%d zero_deltas=%.1f%% (sink %d)%n",
                System.getProperty("java.version"), System.getProperty("os.name"), 2L * n, perCall, minDelta,
                100.0 * zeroDeltas / n, sink & 1);
    }
}
