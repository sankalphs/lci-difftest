(define m '((10 . "X") (9 . "IX") (5 . "V") (4 . "IV") (1 . "I")))
; BUG: 4 is missing
(define (roman n) (let loop ((n n) (m m) (s "")) (cond ((null? m) s) ((>= n (caar m)) (loop (- n (caar m)) m (string-append s (cdar m)))) (else (loop n (cdr m) s)))))
(let loop ((i 1)) (when (<= i 12) (display (roman i)) (newline) (loop (+ i 1))))
