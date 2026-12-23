<?php
// Tiny test runner: every function test_* of the *Test.php files. Exit 1 on a failure, 2 on an error.
declare(strict_types=1);
require __DIR__ . '/../src/Money.php';
set_error_handler(function (int $no, string $msg, string $file, int $line) { throw new ErrorException($msg, 0, $no, $file, $line); });
$filter = $argv[1] ?? '';
$seed = (int) (getenv('TEST_SEED') ?: 0);
foreach (glob(__DIR__ . '/*Test.php') as $f) { require $f; }
$tests = array_values(array_filter(get_defined_functions()['user'], fn ($f) => str_starts_with($f, 'test_') && ($filter === '' || str_contains($f, $filter))));
if ($seed) { mt_srand($seed); shuffle($tests); }
$fail = $err = 0;
foreach ($tests as $t) {
    try { $t(); echo "ok $t\n"; }
    catch (AssertionError $e) { $fail++; echo "not ok $t\n"; echo "::error file=php/tests/" . basename($e->getFile()) . ",line={$e->getLine()},title=$t::{$e->getMessage()}\n"; }
    catch (Throwable $e) { $err++; echo "error $t: " . get_class($e) . "\n"; }
}
printf("DIFF::php_%s=%d tests, %d failed, %d errors\n", $filter ?: 'all', count($tests), $fail, $err);
exit($err ? 2 : ($fail ? 1 : 0));
