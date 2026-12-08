pub fn f(x: Option<i32>) -> i32 {
    let y = 2;
    x.unwrap_or(0)
}
