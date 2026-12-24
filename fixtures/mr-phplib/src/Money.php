<?php

declare(strict_types=1);

namespace Demo\Money;

final class Money
{
    public function __construct(public readonly int $cents) {}

    public function format(): string
    {
        return number_format($this->cents / 100, 2);
    }

    public function half(): int
    {
        return $this->cents / 2;
    }
}
