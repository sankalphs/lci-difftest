package seed

import (
	"os"
	"testing"
	"time"
)

func one(t *testing.T, name string) { // planted bug: parallel tests use one file
	t.Parallel()
	os.WriteFile("out.tmp", []byte(name), 0o644)
	time.Sleep(300 * time.Millisecond)
	if b, _ := os.ReadFile("out.tmp"); string(b) != name {
		t.Fatalf("got %s", b)
	}
}
func TestA(t *testing.T) { one(t, "a") }
func TestB(t *testing.T) { one(t, "b") }
