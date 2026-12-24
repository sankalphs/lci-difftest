package lt

import (
	"context"
	"os"
	"testing"
	"time"

	"github.com/redis/go-redis/v9"
)

func client(t *testing.T) *redis.Client {
	c := redis.NewClient(&redis.Options{Addr: os.Getenv("REDIS_ADDR"), MaxRetries: 5})
	t.Cleanup(func() { c.Close() })
	return c
}

func TestStream(t *testing.T) {
	ctx, c := context.Background(), client(t)
	for i := 0; i < 3; i++ {
		if err := c.XAdd(ctx, &redis.XAddArgs{Stream: "s", Values: map[string]any{"i": i}}).Err(); err != nil {
			t.Fatal(err)
		}
	}
	if n := c.XLen(ctx, "s").Val(); n != 3 {
		t.Fatalf("stream has %d entries", n)
	}
}

func TestLock(t *testing.T) { // planted: the lock has no expiry
	ctx, c := context.Background(), client(t)
	c.SetNX(ctx, "lock", 1, 0)
	time.Sleep(1200 * time.Millisecond)
	if !c.SetNX(ctx, "lock", 2, time.Second).Val() {
		t.Fatal("lock is still held")
	}
}
