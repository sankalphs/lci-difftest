package main

import (
	"context"
	"flag"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/signal"
	"runtime/debug"
	"syscall"

	"example.test/server"
)

var version = "dev"

func main() {
	addr := flag.String("addr", "127.0.0.1:18732", "address")
	show := flag.Bool("version", false, "print the version")
	flag.Parse()
	if *show {
		bi, _ := debug.ReadBuildInfo()
		m := "none"
		for _, s := range bi.Settings {
			if s.Key == "vcs.modified" {
				m = s.Value
			}
		}
		fmt.Printf("%s modified=%s\n", version, m)
		return
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	srv := &http.Server{Addr: *addr, Handler: server.Handler(new(server.Counter))}
	go func() {
		<-ctx.Done()
		fmt.Println("shutdown")
		srv.Close()
	}()
	if err := srv.ListenAndServe(); err != http.ErrServerClosed {
		log.Fatal(err)
	}
}
