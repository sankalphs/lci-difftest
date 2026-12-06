//! zncrate: tiny parsing helpers.

/// Parse a "k=v" pair.
pub fn parse_pair(s: &str) -> Option<(&str, &str)> {
    let mut it = s.splitn(2, '=');
    let k = it.next()?;
    let v = it.next()?;
    Some((k.trim(), v.trim()))
}

/// Sum a list of numbers.
pub fn total(xs: &[i64]) -> i64 {
    // PLANTED: clippy::needless_range_loop (warning, -D warnings makes it an error)
    let mut t = 0;
    for i in 0..xs.len() {
        t += xs[i];
    }
    t
}

/// Pretty label, only with the `fancy` feature.
#[cfg(feature = "fancy")]
pub fn label(s: &str) -> String {
    // PLANTED: wrong decoration, the fancy test expects "[ s ]"
    format!("[{}]", s)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pair() {
        assert_eq!(parse_pair("a = 1"), Some(("a", "1")));
        assert_eq!(parse_pair("nope"), None);
    }

    #[test]
    fn sums() {
        assert_eq!(total(&[1, 2, 3]), 6);
    }

    #[cfg(feature = "fancy")]
    #[test]
    fn fancy_label() {
        assert_eq!(label("x"), "[ x ]");
    }

    #[cfg(feature = "unstable")]
    #[test]
    fn unstable_only() {
        assert!(cfg!(feature = "unstable"));
    }
}

pub fn version()->&'static str{"0.2.0"}
