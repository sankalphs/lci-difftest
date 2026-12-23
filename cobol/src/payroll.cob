identification division.
program-id. payroll.
environment division.
input-output section.
file-control.
    select staff assign to "PAYIN" organization line sequential.
    select report-file assign to "PAYOUT" organization line sequential.
data division.
file section.
fd  staff.
01  staff-line.
    05  staff-name      pic x(12).
    05  staff-hours     pic 9(3).
    05  staff-rate      pic 9(3)v99.
fd  report-file.
01  report-line         pic x(40).
working-storage section.
01  at-end              pic x value "n".
01  gross               pic 9(6)v99.
01  tax                 pic 9(6)v99.
01  net                 pic 9(6)v99.
01  net-total           pic 9(7)v99 value 0.
01  rows-read           pic 9(4) value 0.
01  detail-line.
    05  d-name          pic x(20).
    05  d-net           pic z(6)9.99.
01  total-line.
    05  filler          pic x(20) value "TOTAL".
    05  t-net           pic z(6)9.99.
procedure division.
main-para.
    open input staff output report-file
    perform until at-end = "y"
        read staff
            at end move "y" to at-end
            not at end perform one-person
        end-read
    end-perform
    move net-total to t-net
    write report-line from total-line
    close staff report-file
    if rows-read = 0
        move 4 to return-code
    end-if
    stop run.
one-person.
    add 1 to rows-read
    compute gross rounded = staff-hours * staff-rate
        on size error move 12 to return-code
    end-compute
    call "TAX" using gross tax
    subtract tax from gross giving net
    add net to net-total
    move staff-name to d-name
    move net to d-net
    write report-line from detail-line.
end program payroll.
