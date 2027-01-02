fn add(a: u8, b: u8) -> u8 {
    a + b
}

fn main() {
    let v: Vec<u8> = std::env::args().skip(1).map(|x| x.parse().unwrap()).collect();
    println!("{}", add(v[0], v[1]));
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn small() {
        assert_eq!(add(1, 2), 3);
    }
    #[test]
    fn wraps() {
        assert_eq!(add(std::hint::black_box(255), 1), 0);
    }
}
