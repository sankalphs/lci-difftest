#!/bin/bash
got=$(bash lib/greet.sh bob); echo "got: $got"
echo result > "$TEST_UNDECLARED_OUTPUTS_DIR/result.txt"
[ "$got" = "hello bob" ]
