fn main() {
    let xs: Vec<i64> = std::env::args().skip(1).filter_map(|a| a.parse().ok()).collect();
    if calc::is_empty(&xs) {   eprintln!("no numbers"); std::process::exit(3); }
    println!("{}", calc::add(xs[0], *xs.last().unwrap()));
}
