fn cols() -> usize {
    env!("COLS").parse().unwrap()
}

fn main() {
    println!("{} {}", env!("CARGO_PKG_VERSION"), cols());
}

#[test]
fn two() {
    assert_eq!(cols(), 2);
}
