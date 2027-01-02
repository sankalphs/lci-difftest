pub fn inc(x: u8) -> u8 { x + 1 }

#[cfg(test)]
mod t {
    #[test]
    fn good() { assert_eq!(super::inc(1), 2); }
    #[test]
    fn overflow() { assert_eq!(super::inc(255), 0); }
}
