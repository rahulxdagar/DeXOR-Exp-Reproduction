package repro;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

/** Loads the value column of a <timestamp,value> CSV into memory. */
final class Data {

    static final class Series {
        final double[] values;
        final String[] text;

        Series(double[] values, String[] text) {
            this.values = values;
            this.text = text;
        }
    }

    /**
     * @param mode "prefix": stop at the first value Double.parseDouble rejects, which is
     *             what the authors' harness does; "skip-empty": skip empty values and keep going
     */
    static Series load(File f, String mode) throws IOException {
        List<String> text = new ArrayList<>();
        try (BufferedReader r = new BufferedReader(new FileReader(f))) {
            r.readLine(); // header
            String line;
            while ((line = r.readLine()) != null) {
                int c = line.indexOf(',');
                String v = c < 0 ? "" : line.substring(c + 1).trim();
                if (v.isEmpty() || !parses(v)) {
                    if (mode.equals("prefix")) break;
                    continue;
                }
                text.add(v);
            }
        }
        double[] values = new double[text.size()];
        for (int i = 0; i < values.length; i++) values[i] = Double.parseDouble(text.get(i));
        return new Series(values, text.toArray(new String[0]));
    }

    private static boolean parses(String v) {
        try {
            Double.parseDouble(v);
            return true;
        } catch (NumberFormatException e) {
            return false;
        }
    }
}
