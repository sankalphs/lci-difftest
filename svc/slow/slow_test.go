package slow

import (
	"testing"
	"time"
)

func TestTimeout(t *testing.T) { time.Sleep(10 * time.Second) }
