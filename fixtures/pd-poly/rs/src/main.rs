fn fib(n: u32) -> u32 {
    let (mut a, mut b) = (0u32, 1u32);
    for _ in 0..n {
        (a, b) = (b, a.wrapping_add(b)); // planted bug: 32 bits are not enough for fib(50)
    }
    a
}

fn main() {
    for n in [0, 1, 10, 50] {
        println!("{n} {}", fib(n));
    }
}

#[test]
fn small() {
    assert_eq!(fib(10), 55);
}
