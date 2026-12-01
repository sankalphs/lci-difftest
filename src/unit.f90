program unit
  use grid
  implicit none
  character(20) :: arg
  real(8) :: x(3), z
  integer, pointer :: p
  call get_command_argument(1, arg)
  x = [0d0, 5d0, 4d0]; z = x(1)
  select case (arg)
  case ('fpe'); print *, 1d0 / z; if (z == 0) error stop 3
  case ('segv'); nullify(p); p = 4; print *, p
  case default
    call relax(x, 1)
    if (abs(x(2) - 2.0d0) > 1d-9) then; print '(a)', '::error title=relax::wrong value'; error stop 7; end if
    print *, 'ok'
  end select
end program
