fn main() {
    let v = std::env::args().nth(1).unwrap_or_default();
    std::process::exit(ni::parse(&v).map(|x| x as i32 + 40).unwrap_or(2));
}
