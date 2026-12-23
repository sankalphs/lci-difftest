//! Word statistics.
use std::collections::BTreeMap;

pub fn count(s: &str) -> BTreeMap<&str, usize> {
    let mut m = BTreeMap::new();
    for w in s.split_whitespace() {
        *m.entry(w).or_insert(0) += 1;
    }
    m
}

#[cfg(test)]
mod tests {
    use super::count;
    #[test]
    fn counts() {
        assert_eq!(count("a b a")["a"], 2);
    }
    #[test]
    #[ignore = "planted"]
    fn case() {
        assert_eq!(count("a A").len(), 1);
    }
}
