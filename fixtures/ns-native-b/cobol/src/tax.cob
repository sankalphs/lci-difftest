identification division.
program-id. TAX.
data division.
working-storage section.
copy "rates.cpy".
linkage section.
01  gross       pic 9(6)v99.
01  tax         pic 9(6)v99.
procedure division using gross tax.
    if gross > high-limit
        compute tax rounded = high-limit * base-rate + (gross - high-limit) * high-rate
    else
        compute tax rounded = gross * base-rate
    end-if
    goback.
end program TAX.
