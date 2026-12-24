package cart

import (
	"sync"
	"testing"
)

func find(m map[string]*int, k string) int {
	return *m[k]
}

func TestFind(t *testing.T) {
	var wg sync.WaitGroup
	stop := make(chan bool)
	for i := 0; i < 5; i++ {
		wg.Add(1)
		go func() { defer wg.Done(); <-stop }()
	}
	t.Log(find(map[string]*int{}, "x"))
}
