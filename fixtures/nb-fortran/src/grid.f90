module grid
  implicit none
contains
  subroutine load(file, a)
    character(*), intent(in) :: file
    real(8), allocatable, intent(out) :: a(:)
    integer :: u, n, unused
    open(newunit=u, file=file, status='old', action='read')
    read(u, *) n
    allocate(a(n))
    read(u, *) a
    close(u)
  end subroutine
  subroutine relax(a, steps)
    real(8), intent(inout) :: a(:)
    integer, intent(in) :: steps
    integer :: s, i
    do s = 1, steps
      !$omp parallel do
      do i = 2, size(a) - 1   ! BUG: in place, a race with threads
        a(i) = 0.5d0 * (a(i-1) + a(i+1))
      end do
    end do
  end subroutine
end module
