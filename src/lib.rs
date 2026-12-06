pub fn add(a: i32, b: i32) -> i32 {
    let unused_planted = 1;
    a + b
}

pub fn is_on(x: bool) -> bool {
    if x == true { return true; }
    false
}

pub fn   badly_formatted( ) -> i32 { 7 }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn passing_add() {
        assert_eq!(add(2, 2), 4);
    }

    #[test]
    fn failing_planted() {
        assert_eq!(add(2, 2), 5, "planted failure");
    }
}
