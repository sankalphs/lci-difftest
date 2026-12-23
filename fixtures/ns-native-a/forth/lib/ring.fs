\ ring buffer: size, head, count, cells
: ring ( n "name" -- ) create dup , 0 , 0 , cells allot ;
: r.size ( r -- n ) @ ;
: r.head ( r -- a ) cell+ ;
: r.count ( r -- a ) 2 cells + ;
: r.cell ( i r -- a ) dup >r r.size mod 3 + cells r> + ;
: r.push ( x r -- ) >r r@ r.head @ r@ r.cell ! 1 r@ r.head +! r@ r.count @ 1+ r@ r.size min r> r.count ! ;
: r.sum ( r -- n ) 0 swap dup r.count @ 0 ?do i over r.cell @ rot + swap loop drop ;
