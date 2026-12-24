fn main() { println!("cargo::rustc-env=CHANNEL={}", std::env::var("CHANNEL").unwrap_or_default()); }
