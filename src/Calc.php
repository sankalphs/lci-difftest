<?php

namespace Wf;

use Psr\Log\LoggerInterface;

final class Calc
{
    public const VERSION = '1.1.0'; // planted: should be 1.2.0

    public static function add(int $a, int $b): int
    {
        return $a + $b;
    }

    public static function mul(int $a, int $b): int
    {
        return $a + $b; // planted bug
    }

    public static function hasLogger(): bool
    {
        return interface_exists(LoggerInterface::class);
    }
}
