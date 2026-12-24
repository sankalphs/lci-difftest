package main

import (
	"errors"
	"testing"

	"github.com/gen2brain/beeep"
	"github.com/jezek/xgb"
	"github.com/zalando/go-keyring"
)

func TestTitle(t *testing.T) {
	if Title(2) != "2 notes" {
		t.Fatal(Title(2))
	}
}

func TestKeyring(t *testing.T) { // no keyring on a runner
	if err := keyring.Set("lj-note", "ci", "x"); err != nil {
		t.Fatal(err)
	}
	if v, err := keyring.Get("lj-note", "ci"); err != nil || v != "x" {
		t.Fatal(v, err)
	}
}

func TestLoggedOut(t *testing.T) { // correct on GitHub: there is no login
	if v, err := keyring.Get("acme-cli", "dev"); err == nil || !errors.Is(err, keyring.ErrNotFound) && v != "" {
		t.Fatalf("logged in with %q", v)
	}
}

func TestNotify(t *testing.T) {
	if err := beeep.Notify("build", "done", ""); err != nil {
		t.Fatal(err)
	}
}

func TestX11(t *testing.T) { // xvfb-run is missing
	c, err := xgb.NewConn()
	if err != nil {
		t.Fatal(err)
	}
	c.Close()
}
