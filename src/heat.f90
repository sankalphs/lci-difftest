program heat
  use grid
  !$ use omp_lib
  implicit none
  character(200) :: arg
  real(8), allocatable :: a(:)
  integer :: i, n
  call get_command_argument(1, arg)
  if (arg == '--threads') then
    n = 1
    !$ n = omp_get_max_threads()
    print '(i0)', n
    stop
  end if
  call load(trim(arg), a)
  call relax(a, 3)
  do i = 1, size(a); print '(f12.6)', a(i); end do
end program
