package race

// Count increments a shared counter from two goroutines without a lock.
func Count() int {
	n := 0
	done := make(chan bool)
	go func() { n++; done <- true }()
	n++
	<-done
	return n
}
