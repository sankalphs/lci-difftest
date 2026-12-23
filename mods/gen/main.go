// Command gen writes a Go map of units.
package main

import (
	"bytes"
	"embed"
	"flag"
	"go/format"
	"log"
	"os"
	"sort"
	"strings"
	"text/template"
)

//go:embed internal/tmpl/*.tmpl
var fs embed.FS

func main() {
	out := flag.String("out", "", "output file")
	pkg := flag.String("pkg", "main", "package")
	flag.Parse()
	args := flag.Args()
	sort.Strings(args)
	var kv [][]string
	for _, a := range args {
		kv = append(kv, strings.SplitN(a, "=", 2))
	}
	var b bytes.Buffer
	t := template.Must(template.ParseFS(fs, "internal/tmpl/*.tmpl"))
	if err := t.ExecuteTemplate(&b, "table.tmpl", map[string]any{"Pkg": *pkg, "KV": kv, "By": os.Getenv("GOFILE")}); err != nil {
		log.Fatal(err)
	}
	src, err := format.Source(b.Bytes())
	if err != nil {
		log.Fatal(err)
	}
	if err := os.WriteFile(*out, src, 0o644); err != nil {
		log.Fatal(err)
	}
}
