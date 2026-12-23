fn sub(a: i32, b: i32) -> i32 {
    return a + b;
}
fn main() {
  let unused = 1;
    println!("{}", sub(3, 1));
}
#[test]
fn t() { assert_eq!(sub(3, 1), 2); }
