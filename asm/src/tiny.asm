%include "exit.inc"
        global _start
        extern table_sum
        section .note.GNU-stack noalloc noexec nowrite progbits
        section .text
_start: call    table_sum
        mov     edi, eax
        sys_exit
