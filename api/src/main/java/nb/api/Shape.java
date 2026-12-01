package nb.api;

import nb.proc.Named;

public sealed interface Shape {
    double area();
    double perimeter();
    @Named("circle") record Circle(double r) implements Shape { public double area() { return Math.PI * r * r; } public double perimeter() { return 2 * Math.PI * r; } }
    @Named("box") record Box(double a, double b) implements Shape { public double area() { return a * b; } public double perimeter() { return 2 * (a + b); } }
}
