fn main() {
    println!("rs ok");
}

#[cfg(test)]
mod tests {
    use std::{fs, thread, time::Duration};

    fn store(name: &str) {
        let f = std::env::temp_dir().join("mz-exports.txt");
        fs::write(&f, name).unwrap();
        thread::sleep(Duration::from_millis(300));
        assert_eq!(fs::read_to_string(&f).unwrap(), name);
    }

    #[test]
    fn one() {
        store("one");
    }

    #[test]
    fn two() {
        store("two");
    }
}
