pub fn parse(s: &str) -> Result<u32, std::num::ParseIntError> {
    let unused = 1;
    s.trim().parse()
}

/// ```
/// assert!(ni::empty(""));
/// assert!(ni::empty(" "));
/// ```
pub fn empty(s: &str) -> bool {
      s.len() == 0
}

#[cfg(test)]
mod tests {
    #[test]
    fn ok() {
        assert_eq!(super::parse(" 7 ").unwrap(), 7);
    }
    #[test]
    fn neg() {
        assert_eq!(super::parse("-7").unwrap(), 7);
    }
}
