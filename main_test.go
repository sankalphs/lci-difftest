package main

import "testing"

func TestReleaseParse(t *testing.T) {
	if got := Release("u-git-v1.2.0"); got != "1.2.0" {
		t.Fatalf("Release = %q", got)
	}
}

// The build must come from a tagged commit: fails on any build that is not
// exactly at a tag (a shallow checkout gives the bare SHA).
func TestBuildIsRelease(t *testing.T) {
	t.Logf("version %s", version)
	if Release(version) == "" {
		t.Fatalf("not a release build: %q", version)
	}
}
