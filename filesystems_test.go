package main

import (
	"path/filepath"
	"testing"
)

func TestFindMountsTempDir(t *testing.T) {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	ms, err := findMounts([]Mount{{Mountpoint: filepath.Dir(dir)}}, dir)
	if err != nil {
		t.Fatal(err)
	}
	if len(ms) != 1 {
		t.Fatalf("findMounts(%q) found %d mounts, want 1", dir, len(ms))
	}
}
