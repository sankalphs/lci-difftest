use pyo3::prelude::*;

mod ops;

#[pyfunction]
fn total(v: Vec<i32>) -> i32 {
    ops::total(&v)
}

#[pymodule]
fn rsum(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(total, m)?)
}
