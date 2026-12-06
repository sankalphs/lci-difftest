fn main() {
    let arg = std::env::args().nth(1).unwrap_or_default();
    match arg.as_str() {
        "ok" => println!("ok"),
        "exit42" => std::process::exit(42),
        _ => {
            let v: Vec<i32> = Vec::new();
            println!("{}", v[3]);
        }
    }
}
