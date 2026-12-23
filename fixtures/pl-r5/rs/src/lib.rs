#[cfg(test)]
mod tests {
    use std::{fs::OpenOptions, io::Write, thread, time::Duration};
    fn ev(s: &str) { let p = std::env::var("RUNNER_TEMP").unwrap() + "/rev"; writeln!(OpenOptions::new().create(true).append(true).open(p).unwrap(), "{s}").unwrap(); }
    #[test] fn a_fails() { ev("a"); assert_eq!(1, 2); }
    #[test] fn b_hangs() { ev("b"); thread::sleep(Duration::from_secs(300)); ev("bend"); }
}
