/// Parses "a,b,c" into numbers and sums them.
pub fn sum_csv(s: &str) -> i64 {
    s.split(',').filter_map(|t| t.trim().parse::<i64>().ok()).sum()
}

/// Planted bug: the mean of an empty slice should be None, and the division truncates.
pub fn mean(v: &[i64]) -> Option<i64> {
    if v.is_empty() {
        return Some(0);
    }
    Some(v.iter().sum::<i64>() / v.len() as i64)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sum_ok() {
        assert_eq!(sum_csv("1, 2,x,3"), 6);
    }

    #[test]
    fn planted_mean_empty() {
        assert_eq!(mean(&[]), None);
    }
}
