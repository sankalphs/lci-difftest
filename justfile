default: test
ci := env_var_or_default("CI", "no")
test:
    @echo "RAN just test ci={{ci}} os={{os()}}"
fail:
    @exit 7
