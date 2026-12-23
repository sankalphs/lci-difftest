package geo.shape;

import java.util.Locale;

public sealed interface Shape permits Shape.Circle, Shape.Rect {
    double area();

    record Circle(double r) implements Shape {
        public double area() { return Math.PI * r * r; }
    }

    record Rect(double w, double h) implements Shape {
        public Rect {
            if (w < 0 || h < 0) throw new IllegalArgumentException("negative: " + w + "x" + h);
        }
        public double area() { return w * h; }
    }

    static String describe(Shape s) {
        return switch (s) {
            case Circle c -> String.format("circle %.2f", c.area());
            case Rect r when r.w() == r.h() -> String.format(Locale.ROOT, "square %.2f", r.area());
            case Rect r -> String.format(Locale.ROOT, "rect %.2f", r.area());
        };
    }
}
