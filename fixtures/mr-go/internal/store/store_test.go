package store

import (
	"sync"
	"testing"
)

func TestAdd(t *testing.T) {
	s := New()
	s.Add("a", 1)
	if s.Len() != 1 {
		t.Fatal(s.Len())
	}
}

// planted bug: data race, found only with -race
func TestRace(t *testing.T) {
	s := New()
	var wg sync.WaitGroup
	var mu, mu2 sync.Mutex
	for i, m := range []*sync.Mutex{&mu, &mu2} {
		wg.Add(1)
		go func() { defer wg.Done(); m.Lock(); defer m.Unlock(); s.Add("k", i) }()
	}
	wg.Wait()
}
