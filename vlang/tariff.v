module main

const table = $embed_file('steps.csv').to_string()

struct Step {
	from  int
	cents int
}

fn steps() []Step {
	mut out := []Step{}
	for line in table.split_into_lines() {
		cells := line.split(',')
		if cells.len == 2 {
			out << Step{cells[0].int(), cells[1].int()}
		}
	}
	return out
}

// price returns the price in cents of a number of units, with a lower unit price for each step.
fn price(units int) !int {
	if units < 0 {
		return error('negative units')
	}
	mut unit := 0
	for s in steps() {
		if units >= s.from {
			unit = s.cents
		}
	}
	return units * unit
}
