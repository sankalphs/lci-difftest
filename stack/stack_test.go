package stack

import "testing"

func TestPush(t *testing.T) {
	s := New()
	done := make(chan bool)
	go func() { s.Push(1); done <- true }()
	n := s.Len()
	<-done
	if n+s.Len() < 1 {
		t.Fatal("empty")
	}
}

func TestPopEmpty(t *testing.T) {
	New().Pop()
}
