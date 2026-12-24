pub fn total(sum: u32, discount: u32) -> u32 {
    sum - sum * discount / 20
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn discount() {
        assert_eq!(total(200, 10), 180);
    }

    #[test]
    fn plain_0() {
        assert_eq!(total(0, 0), 0);
    }

    #[test]
    fn plain_1() {
        assert_eq!(total(1, 0), 1);
    }

    #[test]
    fn plain_2() {
        assert_eq!(total(2, 0), 2);
    }

    #[test]
    fn plain_3() {
        assert_eq!(total(3, 0), 3);
    }

    #[test]
    fn plain_4() {
        assert_eq!(total(4, 0), 4);
    }

    #[test]
    fn plain_5() {
        assert_eq!(total(5, 0), 5);
    }

    #[test]
    fn plain_6() {
        assert_eq!(total(6, 0), 6);
    }

    #[test]
    fn plain_7() {
        assert_eq!(total(7, 0), 7);
    }
}
