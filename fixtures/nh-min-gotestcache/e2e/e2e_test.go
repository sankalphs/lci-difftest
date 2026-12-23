package e2e

import (
	"io"
	"net/http"
	"os/exec"
	"testing"
)

func TestServer(t *testing.T) {
	r, err := http.Get("http://127.0.0.1:18437/total")
	if err != nil {
		t.Fatal(err)
	}
	if b, _ := io.ReadAll(r.Body); string(b) != "total=5" {
		t.Fatalf("body = %s", b)
	}
}

func TestScript(t *testing.T) {
	if b, _ := exec.Command("sh", "../sum.sh", "2", "3").Output(); string(b) != "5\n" {
		t.Fatalf("sum = %s", b)
	}
}
