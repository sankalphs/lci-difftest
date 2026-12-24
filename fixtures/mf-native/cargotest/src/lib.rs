pub fn total(n: u32) -> u32 { n }

#[cfg(test)]
mod tests {
    #[test]
    fn quantity() {
        assert_eq!(super::total(2), 6, "quantity is ignored");
    }
}
