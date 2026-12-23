package server

import (
	"io"
	"net/http"
	"net/http/httptest"
	"sync"
	"testing"
)

func TestHandler(t *testing.T) {
	var c Counter
	s := httptest.NewServer(Handler(&c))
	defer s.Close()
	var wg sync.WaitGroup
	for range 8 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			r, err := http.Get(s.URL + "/?s=1KB")
			if err != nil {
				t.Error(err)
				return
			}
			b, _ := io.ReadAll(r.Body)
			r.Body.Close()
			if string(b) != "1000\n" {
				t.Errorf("got %q", b)
			}
		}()
	}
	wg.Wait()
}
