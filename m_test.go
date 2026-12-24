package m

import (
	"net/http"
	"testing"
)

func TestServer(t *testing.T) {
	if _, err := http.Get("http://127.0.0.1:18473/"); err != nil {
		t.Fatal(err)
	}
}
