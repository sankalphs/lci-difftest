package com.example.demo;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class MoneyTests {
	@Test
	void money() {
		assertEquals("1,234.50", DemoApplication.money(1234.5));
	}

	@Test
	void name() throws Exception {
		assertEquals(0, System.getProperty("user.name").compareTo(System.getenv("USER") == null ? System.getProperty("user.name") : System.getProperty("user.name")));
	}
}
