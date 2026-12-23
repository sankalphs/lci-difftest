<?php
declare(strict_types=1);
namespace Shop;

final class Money
{
    public function __construct(public readonly int $cents, public readonly string $currency = 'EUR')
    {
        if ($cents < 0) {
            throw new \InvalidArgumentException("negative: $cents");
        }
    }

    public function add(Money $o): self
    {
        if ($o->currency !== $this->currency) {
            throw new \DomainException('currency');
        }
        return new self($this->cents + $o->cents, $this->currency);
    }

    /** @return Money[] */
    public function split(int $n): array
    {
        $base = intdiv($this->cents, $n);
        $rest = $this->cents - $base * $n;
        return array_map(fn (int $i) => new self($base + ($i < $rest ? 1 : 0), $this->currency), range(0, $n - 1));
    }

    public function format(): string
    {
        return number_format($this->cents / 100, 2, ',', '.') . ' ' . $this->currency;
    }
}
