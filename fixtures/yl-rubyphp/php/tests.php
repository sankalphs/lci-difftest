<?php
require __DIR__ . "/good.php";
$fail = 0;
if (add(2, 2) !== 4) { echo "FAIL add
"; $fail++; }
if (add(2, 2) !== 5) { echo "FAIL planted
"; $fail++; }
echo "failures: $fail
";
exit($fail > 0 ? 1 : 0);
