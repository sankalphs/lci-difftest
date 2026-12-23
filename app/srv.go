package main

import (
	"fmt"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func ev(s string) {
	f, _ := os.OpenFile(os.Getenv("RUNNER_TEMP")+"/gev", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o644)
	fmt.Fprintln(f, s)
	f.Close()
}

func main() {
	c := make(chan os.Signal, 9)
	signal.Notify(c)
	ev("start")
	for {
		select {
		case s := <-c:
			if s != syscall.SIGURG {
				ev(s.String())
			}
		case <-time.After(200 * time.Second):
			return
		}
	}
}
