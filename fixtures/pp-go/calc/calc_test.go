package calc

import (
	"fmt"
	"os"
	"testing"
	"time"
)

func TestOK(t *testing.T)      { fmt.Println("::notice file=calc/calc_test.go,line=9::go test") }
func TestPlanted(t *testing.T) { if g := Add(2, 2); g != 5 { t.Errorf("got %d, want 5\nsecond 100%%", g) } }
func TestSub(t *testing.T) {
	for _, n := range []string{"a", "b b", "é"} {
		t.Run(n, func(t *testing.T) { if n == "é" { t.Fatal("no") } })
	}
}
func TestSkip(t *testing.T) { t.Skip("why") }
func TestEnv(t *testing.T) {
	st, _ := os.Stdin.Stat()
	fmt.Println("env", os.Getenv("CI"), os.Getenv("GITHUB_ACTIONS"), st.Mode()&os.ModeCharDevice != 0)
}
func TestOutput(t *testing.T) { time.Sleep(time.Millisecond); fmt.Print("no newline") }
func ExampleAdd() {
	fmt.Println(Add(1, 1))
	// Output: 3
}
func FuzzAdd(f *testing.F) { f.Add(1, 2); f.Fuzz(func(t *testing.T, a, b int) { if a == 1 { t.Error("seed") } }) }
