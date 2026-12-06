package main

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestMeanHandler(t *testing.T) {
	rec := httptest.NewRecorder()
	meanHandler(rec, httptest.NewRequest(http.MethodGet, "/mean?x=1,2,6", nil))
	if rec.Code != 200 || !strings.Contains(rec.Body.String(), `"mean":3`) {
		t.Fatalf("got %d %q", rec.Code, rec.Body.String())
	}
}

func TestMeanHandlerEmpty(t *testing.T) {
	rec := httptest.NewRecorder()
	meanHandler(rec, httptest.NewRequest(http.MethodGet, "/mean", nil))
	if rec.Code != http.StatusUnprocessableEntity {
		t.Fatalf("got %d", rec.Code)
	}
}
