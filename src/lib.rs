//! Small geometry helpers.

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Point {
    pub x: f64,
    pub y: f64,
}

pub fn distance(a: Point, b: Point) -> f64 {
    ((a.x - b.x).powi(2) + (a.y - b.y).powi(2)).sqrt()
}

pub fn perimeter(points: &[Point]) -> f64 {
    // planted lint: clippy::len_zero
    if points.len() == 0 {
        return 0.0;
    }
    let mut total = 0.0;
    for i in 0..points.len() {
        total += distance(points[i], points[(i + 1) % points.len()]);
    }
    total
}

/// Area of a polygon (shoelace formula).
pub fn area(points: &[Point]) -> f64 {
    let n = points.len();
    let mut s = 0.0;
    for i in 0..n {
        let (p, q) = (points[i], points[(i + 1) % n]);
        s += p.x * q.y - q.x * p.y;
    }
    // planted bug: missing abs(), clockwise polygons are negative
    s / 2.0
}

#[cfg(test)]
mod tests {
    use super::*;

    fn square() -> Vec<Point> {
        vec![
            Point { x: 0.0, y: 0.0 },
            Point { x: 0.0, y: 2.0 },
            Point { x: 2.0, y: 2.0 },
            Point { x: 2.0, y: 0.0 },
        ]
    }

    #[test]
    fn distance_345() {
        let (a, b) = (Point { x: 0.0, y: 0.0 }, Point { x: 3.0, y: 4.0 });
        assert_eq!(distance(a, b), 5.0);
    }

    #[test]
    fn perimeter_square() {
        assert_eq!(perimeter(&square()), 8.0);
    }

    #[test]
    fn area_clockwise_square() {
        assert_eq!(area(&square()), 4.0);
    }
}
