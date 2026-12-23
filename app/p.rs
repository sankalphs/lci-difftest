use std::io::Write;
fn f(n: u64) -> u64 { let a = [n; 1000]; if n == u64::MAX { 0 } else { f(n + 1) + a[(n % 1000) as usize] } }
fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("panic") => panic!("planted"),
        Some("abort") => std::process::abort(),
        Some("pipe") => { let o = std::io::stdout(); let mut o = o.lock(); for i in 0..200000 { writeln!(o, "line {}", i).unwrap(); } }
        _ => println!("{}", f(0)),
    }
}
