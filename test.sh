test "$(sh ./schema_gen.sh)" = "$(cat schema.txt)" || { echo "schema_gen.sh is old"; exit 1; }
