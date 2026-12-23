package main

import (
	"fmt"
	"os"

	"github.com/go-git/go-git/v5"
	"github.com/go-git/go-git/v5/plumbing/object"
)

func main() {
	r, err := git.PlainOpenWithOptions("..", &git.PlainOpenOptions{DetectDotGit: true})
	if err != nil {
		fmt.Println("DIFF::gogit=open", err)
		os.Exit(1)
	}
	h, _ := r.Head()
	it, err := r.Log(&git.LogOptions{From: h.Hash()})
	if err != nil {
		fmt.Println("DIFF::gogit=log", err)
		os.Exit(1)
	}
	n := 0
	err = it.ForEach(func(*object.Commit) error { n++; return nil })
	fmt.Println("DIFF::gogit=", n, err)
	if err != nil {
		os.Exit(1)
	}
}
