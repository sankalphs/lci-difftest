use clap::Parser;

/// Greets
#[derive(Parser)]
struct Args {
    name: String,
    #[arg(long, env = "GREETING", default_value = "Hello")]
    greeting: String,
}

fn main() {
    let a = Args::parse();
    println!("{} {}", a.greeting, a.name);
}
