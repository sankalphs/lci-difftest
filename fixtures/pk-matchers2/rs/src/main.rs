fn twice(x: u32) -> u32 { x + x }
fn main() {
    let unused = 3;
    let v: Vec<u32> = std::env::args().map(|a| a.len() as u32).collect();
    println!("{}", twice(v[99]));
}
