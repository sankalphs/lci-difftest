package gomod

import (
	"testing"
	"time"
)

func TestHang(t *testing.T) { time.Sleep(300 * time.Second) }
