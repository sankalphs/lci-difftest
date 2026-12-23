<?php
require __DIR__ . '/../vendor/autoload.php';
$c = new Ni\Cart();
$c->add('a', 1.25);
$c->add('b', 2.25);
echo "DIFF::total=", $c->total(), "\n";
echo "DIFF::log=", interface_exists('Psr\Log\LoggerInterface') ? 'y' : 'n', "\n";
if ($c->total() !== 3.5) { exit(1); }
$c->add('c', 0.13);
if ($c->total() !== 3.63) { fwrite(STDERR, "::error file=tests/run.php,line=10::bad total\n"); exit(255); }
