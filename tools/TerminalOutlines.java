import java.awt.Font;
import java.awt.font.FontRenderContext;
import java.awt.geom.PathIterator;
import java.io.File;

/** Convert the pinned OFL typeface to contours on the builder's 1024-unit grid. */
class TerminalOutlines {
    public static void main(String[] args) throws Exception {
        Font font = Font.createFont(Font.TRUETYPE_FONT, new File(args[0])).deriveFont(1024f);
        FontRenderContext context = new FontRenderContext(null, true, true);
        for (String hex : args[1].split(",")) {
            char character = (char) Integer.parseInt(hex, 16);
            if (!font.canDisplay(character)) continue;
            var glyph = font.createGlyphVector(context, new char[]{character});
            double scale = (11059.0 / 20) / glyph.getGlyphMetrics(0).getAdvanceX();
            var path = glyph.getGlyphOutline(0).getPathIterator(null, 1.0);
            StringBuilder line = new StringBuilder(hex);
            double[] point = new double[6];
            while (!path.isDone()) {
                int segment = path.currentSegment(point);
                if (segment == PathIterator.SEG_MOVETO) line.append(" /");
                if (segment != PathIterator.SEG_CLOSE)
                    line.append(" ").append(Math.round(point[0] * scale)).append(",")
                        .append(Math.round(point[1]));
                path.next();
            }
            System.out.println(line);
        }
    }
}
