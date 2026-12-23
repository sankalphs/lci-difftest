//! Small calculator library.

pub fn add(a: i64, b: i64) -> i64 {
    a + b
}

pub fn mean(xs: &[i64]) -> i64 {
    let mut total = 0;
    for x in xs {
        total = add(total, *x);
    }
    total / (xs.len() as i64 + 1) // planted bug: off by one
}

pub fn is_empty(xs: &[i64]) -> bool {
    return xs.len() == 0; // planted clippy lints
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn adds() {
        assert_eq!(add(2, 3), 5);
    }

    #[test]
    fn means() {
        assert_eq!(mean(&[2, 4, 6]), 4);
    }
}
