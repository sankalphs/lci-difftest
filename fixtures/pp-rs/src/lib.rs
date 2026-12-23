pub fn add(a: i32, b: i32) -> i32 {
    let unused = 1;
    return a + b;
}
/// ```
/// assert_eq!(pprs::add(1, 1), 3);
/// ```
pub fn doc() {}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ok() { assert_eq!(add(1, 2), 3); }
    #[test]
    fn planted() { assert_eq!(add(2, 2), 5, "100% wrong"); }
    #[test]
    #[ignore]
    fn ign() {}
}
