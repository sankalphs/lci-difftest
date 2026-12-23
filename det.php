<?php
require 'vendor/autoload.php';
$d = new OndraM\CiDetector\CiDetector(); $c = $d->detect();
echo get_class($c), ' ', $c->getBranch(), ' ', $c->getCommit() === getenv('GITHUB_SHA') ? 1 : 0, ' ', $c->isPullRequest()->describe(), ' ', $c->getRepositoryName(), "\n";
$o = new Symfony\Component\Console\Output\ConsoleOutput(); echo 'dec ', var_export($o->isDecorated(), true), ' ', (new Symfony\Component\Console\Terminal)->getWidth(), "\n";
var_dump(stream_isatty(STDIN), stream_isatty(STDOUT), PHP_SAPI, stream_get_contents(STDIN));
