; crc and string routines, System V calling convention
        global sumbytes, countch, table_sum
        section .note.GNU-stack noalloc noexec nowrite progbits
        section .rodata
table:  incbin "weights.bin"
table_len equ $ - table
        section .text
; int sumbytes(const unsigned char *p, long n)
sumbytes:
        xor     eax, eax
        test    rsi, rsi
        jz      .done
.next:  movzx   edx, byte [rdi]
        add     eax, edx
        inc     rdi
        dec     rsi
        jnz     .next
.done:  ret
; long countch(const char *s, int c)
countch:
        xor     eax, eax
.loop:  mov     dl, [rdi]
        test    dl, dl
        jz      .end
        inc     rdi
        cmp     dl, sil
        jne     .loop
        inc     rax
        jmp     .loop
.end:   ret
table_sum:
        lea     rdi, [rel table]
        mov     rsi, table_len
        jmp     sumbytes
