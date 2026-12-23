#pragma once
static inline int rounded_div(int a, int b) { return (a >= 0 ? a + b / 2 : a - b / 2) / b; }
