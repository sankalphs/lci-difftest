package stack

import (
	"fmt"
	"sync"

	"github.com/google/uuid"
)

type Stack struct {
	mu sync.Mutex
	v  []int
	id string
}

func New() *Stack { return &Stack{id: uuid.NewString()} }
func (s *Stack) Push(x int) { s.mu.Lock(); s.v = append(s.v, x); s.mu.Unlock() }
func (s *Stack) Len() int   { return len(s.v) }
func (s *Stack) Pop() int {
	x := s.v[len(s.v)-1]
	s.v = s.v[:len(s.v)-1]
	return x
}
func (s *Stack) String() string {
   return fmt.Sprintf("%d %s", s.id, "x")
}
