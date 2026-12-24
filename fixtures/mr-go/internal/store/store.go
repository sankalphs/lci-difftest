// Package store holds items.
package store

import "fmt"

//go:generate go run ../gen kinds_gen.go

// Store is a list.
type Store struct{ m map[string]int }

// New makes a store.
func New() *Store { return &Store{m: map[string]int{}} }

// Add adds n.
func (s *Store) Add(k string, n int) { s.m[k] += n }

// Len is the size.
func (s *Store) Len() int { return len(s.m) }

func (s *Store) debug() { fmt.Printf("%d\n", s.m) }
