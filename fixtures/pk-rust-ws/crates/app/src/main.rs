use std::io::Read;
fn main() {
    let mode = std::env::args().nth(1).unwrap_or_default();
    match mode.as_str() {
        "info" => println!("DIFF::info=git:{} ci:{} dialect:{} debug:{}", env!("IN_GIT"), env!("CI_BUILD"), codec::dialect(), cfg!(debug_assertions)),
        "panic" => panic!("planted"),
        "abort" => std::process::abort(),
        "exit" => std::process::exit(300),
        "flood" => loop {
            println!("y"); // panics on EPIPE when SIGPIPE is ignored
        },
        _ => {
            let mut s = String::new();
            std::io::stdin().read_to_string(&mut s).unwrap();
            println!("{}", codec::rle(s.trim_end()));
        }
    }
}
