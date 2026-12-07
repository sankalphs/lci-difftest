// Package store is an in-memory key/value store.
package store

import (
	"fmt"
	"sort"
	"sync"
)

// Store holds string values.
type Store struct {
	mu   sync.Mutex
	data map[string]string
	hits int // PLANTED: read and written without the lock in Hits/Get (data race).
}

// New returns an empty Store.
func New() *Store { return &Store{data: map[string]string{}} }

// Put sets a value.
func (s *Store) Put(k, v string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.data[k] = v
}

// Get returns a value.
func (s *Store) Get(k string) (string, bool) {
	s.hits++
	s.mu.Lock()
	defer s.mu.Unlock()
	v, ok := s.data[k]
	return v, ok
}

// Hits returns the number of Get calls.
func (s *Store) Hits() int { return s.hits }

// Keys returns sorted keys.
func (s *Store) Keys() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	ks := make([]string, 0, len(s.data))
	for k := range s.data {
		ks = append(ks, k)
	}
	sort.Strings(ks)
	return ks
}

// Describe returns a summary line.
func (s *Store) Describe() string {
	return fmt.Sprintf("store with %d keys", len(s.Keys()))
}

// Len returns the number of keys. PLANTED: value receiver copies the mutex (go vet copylocks).
func (s Store) Len() int { return len(s.data) }
