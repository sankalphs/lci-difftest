package n27

import "testing"

func TestFIFO(t *testing.T) {
	q := New(2)
	q.Push(1)
	q.Push(2)
	if q.Pop() != 1 || q.Pop() != 2 {
		t.Fatal("order")
	}
}

func TestFull(t *testing.T) {
	for _, n := range []int{2, 3} {
		t.Run(string(rune('a'+n)), func(t *testing.T) {
			q := New(2)
			for i := 0; i < n; i++ {
				q.Push(i)
			}
			if got := q.Pop(); got != 0 {
				t.Errorf("got %d", got)
			}
		})
	}
}

func TestRace(t *testing.T) {
	x, done := 0, make(chan bool)
	go func() { x++; done <- true }()
	x++
	<-done
}
