package n27

import "fmt"

type Ring struct{ buf []int; r, n int }

func New(k int) *Ring { return &Ring{buf: make([]int, k)} }

func (q *Ring) Push(v int) {
	q.buf[(q.r+q.n)%len(q.buf)] = v
	q.n++
}

func (q *Ring) Pop() int {
	v := q.buf[q.r]
	q.r = (q.r + 1) % len(q.buf)
	q.n--
	return v
}

func (q *Ring) String() string { return fmt.Sprintf("%d items", q) }
