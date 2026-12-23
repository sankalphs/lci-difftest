use std::time::Duration;

fn main() {
    // planted bug: Duration::from_mins is stable since Rust 1.91, the crate says rust-version 1.90
    println!("{:?}", Duration::from_mins(2));
}
