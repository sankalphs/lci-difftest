pub fn add(a: i32, b: i32) -> i32 {
    a + b
}

pub fn is_five(x: i32) -> bool {
    if x == 5 {
        true
    } else {
        false
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn adds() {
        assert_eq!(add(2, 2), 4);
    }

    #[test]
    fn planted_fail() {
        assert_eq!(add(2, 2), 5, "planted failure");
    }

    #[cfg(feature = "hang")]
    #[test]
    fn hang() {
        std::thread::sleep(std::time::Duration::from_secs(300));
    }
}
