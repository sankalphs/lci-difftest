<?php

require __DIR__ . '/../vendor/autoload.php';

use Wf\Calc;

$tests = [
    'add' => fn () => Calc::add(2, 3) === 5,
    'mul' => fn () => Calc::mul(2, 3) === 6,
    'logger' => fn () => Calc::hasLogger(),
    'version' => fn () => Calc::VERSION === '1.2.0',
];
$fail = 0;
foreach ($tests as $name => $t) {
    $ok = $t();
    echo ($ok ? 'PASS ' : 'FAIL ') . $name . PHP_EOL;
    if (!$ok) {
        $fail++;
    }
}
echo count($tests) . " tests, $fail failures" . PHP_EOL;
exit($fail > 0 ? 1 : 0);
