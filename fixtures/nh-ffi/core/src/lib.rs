use std::os::raw::c_int;
extern "C" {
    fn c_sum(v: *const c_int, n: c_int) -> c_int;
}
/// # Safety
/// `v` points to `n` integers.
#[no_mangle]
pub unsafe extern "C" fn nh_mean(v: *const c_int, n: c_int) -> f64 {
    f64::from(c_sum(v, n)) / f64::from(n)
}
#[cfg(test)]
mod tests {
    #[test]
    fn mean() {
        assert_eq!(unsafe { super::nh_mean([1, 2, 3].as_ptr(), 3) }, 2.0);
    }
}
