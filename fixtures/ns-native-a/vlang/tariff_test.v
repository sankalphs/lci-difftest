module main

fn test_steps() {
	assert steps().len == 3
}

fn test_price() {
	assert price(1)! == 50
	assert price(10)! == 450
	assert price(100)! == 4000
}

fn test_negative() {
	if _ := price(-1) {
		assert false, 'no error for negative units'
	}
}
