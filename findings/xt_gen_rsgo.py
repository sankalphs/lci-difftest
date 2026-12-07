"""Generate the xt Rust (dtolnay components/targets, clippy -D warnings, nextest) and Go
(golangci-lint-action, -race, cgo on/off) fixtures."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xt_gen_js import w, wf, MATRIX  # noqa: E402


def rust():
    fx = 'xt-rust-x'
    w(fx, '.lci.yml', 'remote_actions: true\n')
    w(fx, 'difftest.json', '{"lci_args": ["--isolate"]}\n')
    w(fx, '.gitignore', 'target\n*.log\n')
    w(fx, 'Cargo.toml', '''
        [package]
        name = "geom"
        version = "0.1.0"
        edition = "2021"

        [lib]
        path = "src/lib.rs"
    ''')
    w(fx, 'src/lib.rs', '''
        //! Small geometry helpers.

        #[derive(Debug, Clone, Copy, PartialEq)]
        pub struct Point {
            pub x: f64,
            pub y: f64,
        }

        pub fn distance(a: Point, b: Point) -> f64 {
            ((a.x - b.x).powi(2) + (a.y - b.y).powi(2)).sqrt()
        }

        pub fn perimeter(points: &[Point]) -> f64 {
            // planted lint: clippy::len_zero
            if points.len() == 0 {
                return 0.0;
            }
            let mut total = 0.0;
            for i in 0..points.len() {
                total += distance(points[i], points[(i + 1) % points.len()]);
            }
            total
        }

        /// Area of a polygon (shoelace formula).
        pub fn area(points: &[Point]) -> f64 {
            let n = points.len();
            let mut s = 0.0;
            for i in 0..n {
                let (p, q) = (points[i], points[(i + 1) % n]);
                s += p.x * q.y - q.x * p.y;
            }
            // planted bug: missing abs(), clockwise polygons are negative
            s / 2.0
        }

        #[cfg(test)]
        mod tests {
            use super::*;

            fn square() -> Vec<Point> {
                vec![
                    Point { x: 0.0, y: 0.0 },
                    Point { x: 0.0, y: 2.0 },
                    Point { x: 2.0, y: 2.0 },
                    Point { x: 2.0, y: 0.0 },
                ]
            }

            #[test]
            fn distance_345() {
                let (a, b) = (Point { x: 0.0, y: 0.0 }, Point { x: 3.0, y: 4.0 });
                assert_eq!(distance(a, b), 5.0);
            }

            #[test]
            fn perimeter_square() {
                assert_eq!(perimeter(&square()), 8.0);
            }

            #[test]
            fn area_clockwise_square() {
                assert_eq!(area(&square()), 4.0);
            }
        }
    ''')
    wf(fx, r"""
        name: ci
        on: push
        env:
          CARGO_TERM_COLOR: never
        jobs:
          fmt-wasm:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - id: tc
                uses: dtolnay/rust-toolchain@stable
                with:
                  components: rustfmt
                  targets: wasm32-unknown-unknown
              - run: |
                  echo "DIFF::tc_name=${{ steps.tc.outputs.name }}"
                  echo "DIFF::wasm_installed=$(rustup target list --installed | grep -c wasm32-unknown-unknown)"
                  echo "DIFF::rustfmt=$(cargo fmt --version >/dev/null 2>&1 && echo yes || echo no)"
                  echo "DIFF::cargo_incremental=$CARGO_INCREMENTAL"
                  echo "DIFF::cargo_term_color=$CARGO_TERM_COLOR"
                  echo "DIFF::rustflags=$RUSTFLAGS"
              - run: cargo fmt --all --check
              - run: cargo build --lib --target wasm32-unknown-unknown
              - run: echo "DIFF::wasm_rlib=$(ls target/wasm32-unknown-unknown/debug/*.rlib | xargs -n1 basename)"

          clippy:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: dtolnay/rust-toolchain@stable
                with:
                  components: clippy
              - id: c
                run: cargo clippy --all-targets -- -D warnings 2>&1 | tee c.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::clippy_outcome=${{ steps.c.outcome }}"
                  echo "DIFF::clippy_lints=$(grep -oE 'clippy::[a-z_]+' c.log | sort -u | tr '\n' ',')"

          nextest:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: dtolnay/rust-toolchain@stable
              - uses: taiki-e/install-action@v2
                with:
                  tool: cargo-nextest@0.9.85
              - run: echo "DIFF::nextest=$(cargo nextest --version | head -1 | cut -d' ' -f1-2)"
              - id: n
                run: cargo nextest run --no-fail-fast 2>&1 | tee n.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::nextest_outcome=${{ steps.n.outcome }}"
                  echo "DIFF::nextest_summary=$(grep -oE '[0-9]+ tests? run: [0-9]+ passed[^)]*' n.log | tail -1 | sed -E 's/ *\(.*//')"
                  echo "DIFF::nextest_failed=$(grep -E '^ +FAIL ' n.log | grep -oE 'geom[: ]+[a-z_:]+' | sort -u | tr '\n' ',')"
    """, {'MATRIX': MATRIX})


def go():
    fx = 'xt-go-x'
    w(fx, '.lci.yml', 'remote_actions: true\n')
    w(fx, 'difftest.json', '{"lci_args": ["--isolate"]}\n')
    w(fx, '.gitignore', '*.log\n/bin\n')
    w(fx, 'go.mod', 'module example.com/xtgo\n\ngo 1.23\n')
    w(fx, 'internal/stats/stats.go', '''
        // Package stats has small statistics helpers.
        package stats

        import "sort"

        // Mean is the arithmetic mean; 0 for no values.
        func Mean(xs []float64) float64 {
        	if len(xs) == 0 {
        		return 0
        	}
        	s := 0.0
        	for _, x := range xs {
        		s += x
        	}
        	return s / float64(len(xs))
        }

        // Median is the middle value.
        func Median(xs []float64) float64 {
        	c := append([]float64(nil), xs...)
        	sort.Float64s(c)
        	// planted bug: wrong for even lengths
        	return c[len(c)/2]
        }

        // Counter counts events from many goroutines.
        type Counter struct{ n int }

        // Add adds one. planted bug: no lock.
        func (c *Counter) Add() { c.n++ }

        // N is the count.
        func (c *Counter) N() int { return c.n }
    ''')
    w(fx, 'internal/stats/stats_test.go', '''
        package stats

        import (
        	"sync"
        	"testing"
        )

        func TestMean(t *testing.T) {
        	if got := Mean([]float64{1, 2, 3, 4}); got != 2.5 {
        		t.Fatalf("Mean = %v", got)
        	}
        }

        func TestMedianOdd(t *testing.T) {
        	if got := Median([]float64{3, 1, 2}); got != 2 {
        		t.Fatalf("Median = %v", got)
        	}
        }

        func TestMedianEven(t *testing.T) {
        	if got := Median([]float64{4, 1, 3, 2}); got != 2.5 {
        		t.Fatalf("Median = %v", got)
        	}
        }

        func TestCounter(t *testing.T) {
        	var c Counter
        	var wg sync.WaitGroup
        	for i := 0; i < 8; i++ {
        		wg.Add(1)
        		go func() { defer wg.Done(); c.Add() }()
        	}
        	wg.Wait()
        	if c.N() > 8 {
        		t.Fatal("too many")
        	}
        }
    ''')
    w(fx, 'internal/files/files.go', '''
        // Package files writes report files.
        package files

        import "os"

        // Write writes data to path and removes the temp file.
        func Write(path string, data []byte) error {
        	tmp := path + ".tmp"
        	if err := os.WriteFile(tmp, data, 0o644); err != nil {
        		return err
        	}
        	os.Remove(path) // planted lint: errcheck
        	return os.Rename(tmp, path)
        }
    ''')
    w(fx, 'internal/native/native_cgo.go', '''
        //go:build cgo

        package native

        /*
        static int twice(int x) { return 2 * x; }
        */
        import "C"

        // Twice doubles x in C.
        func Twice(x int) int { return int(C.twice(C.int(x))) }

        // Mode names the build.
        const Mode = "cgo"
    ''')
    w(fx, 'internal/native/native_pure.go', '''
        //go:build !cgo

        package native

        // Twice doubles x.
        func Twice(x int) int { return 2 * x }

        // Mode names the build.
        const Mode = "pure"
    ''')
    w(fx, 'cmd/app/main.go', '''
        package main

        import (
        	"fmt"

        	"example.com/xtgo/internal/native"
        	"example.com/xtgo/internal/stats"
        )

        func main() {
        	fmt.Printf("DIFF::app=%s mean=%v twice=%d\\n", native.Mode, stats.Mean([]float64{1, 2}), native.Twice(21))
        }
    ''')
    wf(fx, r"""
        name: ci
        on: push
        jobs:
          build:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - id: go
                uses: actions/setup-go@v5
                with:
                  go-version-file: go.mod
              - run: |
                  echo "DIFF::go_minor=$(go env GOVERSION | cut -d. -f1-2)"
                  echo "DIFF::cache_hit=${{ steps.go.outputs.cache-hit }}"
                  echo "DIFF::goflags=$(go env GOFLAGS)"
                  echo "DIFF::gotoolchain=$(go env GOTOOLCHAIN)"
              - name: pure build
                env:
                  CGO_ENABLED: '0'
                run: go run ./cmd/app
              - run: go vet ./...
              - name: tests that pass
                run: go test -run 'TestMean|TestMedianOdd' ./...

          lint:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-go@v5
                with:
                  go-version-file: go.mod
                  cache: false
              - id: lint
                uses: golangci/golangci-lint-action@v8
                with:
                  version: v2.1.6
              - if: always()
                run: echo "DIFF::lint_outcome=${{ steps.lint.outcome }}"

          test:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-go@v5
                with:
                  go-version-file: go.mod
              - id: t
                run: go test -count=1 ./... 2>&1 | tee t.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::t_outcome=${{ steps.t.outcome }}"
                  echo "DIFF::t_failed=$(grep -oE -- '--- FAIL: [A-Za-z]+' t.log | sed 's/--- FAIL: //' | sort | tr '\n' ',')"
                  echo "DIFF::t_pkgs=$(grep -E '^(ok|FAIL|\?) ' t.log | awk '{print $1":"$2}' | sort | tr '\n' ',')"

          race:
            runs-on: ubuntu-latest
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-go@v5
                with:
                  go-version-file: go.mod
              - run: echo "DIFF::cgo=$(go env CGO_ENABLED)"
              - run: go run ./cmd/app
              - id: r
                run: go test -race -count=1 -run TestCounter ./internal/stats 2>&1 | tee r.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::race_outcome=${{ steps.r.outcome }}"
                  echo "DIFF::race_seen=$(grep -c 'WARNING: DATA RACE' r.log | awk '{print ($1>0)?"yes":"no"}')"
                  echo "DIFF::race_msg=$(grep -oE 'race detected during execution of test' r.log | head -1)"
    """, {'MATRIX': MATRIX})


if __name__ == '__main__':
    rust(); go()
