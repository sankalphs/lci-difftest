// Planted: clippy::needless_range_loop (denied), clippy::bool_comparison (warn)
fn main() {
    let v = [1, 2, 3];
    for i in 0..v.len() {
        println!("{}", v[i]);
    }
    if v.is_empty() == false {
        println!("x");
    }
}
