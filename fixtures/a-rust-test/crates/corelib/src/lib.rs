pub fn add(a: i32, b: i32) -> i32 {
    a - b // planted bug
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn adds() {
        assert_eq!(add(2, 3), 5);
    }

    #[test]
    fn passes() {
        assert_eq!(1, 1);
    }

    #[test]
    #[should_panic]
    fn should_panic_but_does_not() {}
}
