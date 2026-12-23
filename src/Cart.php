<?php
namespace Ni;

use Psr\Log\LoggerInterface;

final class Cart
{
    private array $items = [];
    public function __construct(private ?LoggerInterface $log = null) {}
    public function add(string $n, float $p): void { $this->items[$n] = $p; }
    public function total(): float { return round(array_sum($this->items), 1); }
}
