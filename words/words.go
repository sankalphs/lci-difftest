package words

import (
	_ "embed"
	"strings"
)

//go:generate ../tools/gen.sh

//go:embed list.txt
var list string

func First() string { return strings.Fields(list)[0] }
