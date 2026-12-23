%macro sys_exit 0
        mov     eax, 60
        syscall
%endmacro
