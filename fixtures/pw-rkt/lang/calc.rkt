#lang racket/base
(require racket/string racket/list)
(provide tokenize evaluate)

(define (tokenize s) (string-split (regexp-replace* #rx"([()+*/-])" s " \\1 ")))

;; precedence climbing; BUG: "-" is right associative
(define (evaluate s)
  (define ts (tokenize s))
  (define (next!) (begin0 (car ts) (set! ts (cdr ts))))
  (define (peek) (and (pair? ts) (car ts)))
  (define (atom)
    (define t (next!))
    (cond [(equal? t "(") (begin0 (expr) (next!))]
          [else (or (string->number t) (error 'calc "bad token ~a" t))]))
  (define (term)
    (let loop ([a (atom)])
      (case (peek)
        [("*") (next!) (loop (* a (atom)))]
        [("/") (next!) (loop (/ a (atom)))]
        [else a])))
  (define (expr)
    (define a (term))
    (case (peek)
      [("+") (next!) (+ a (expr))]
      [("-") (next!) (- a (expr))]
      [else a]))
  (expr))

(module+ main
  (define args (current-command-line-arguments))
  (when (zero? (vector-length args)) (eprintf "usage: calc EXPR\n") (exit 64))
  (displayln (evaluate (vector-ref args 0))))
