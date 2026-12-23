<?php
declare(strict_types=1);
use Shop\Money;
$GLOBALS['registry'] = [];
function eq(mixed $a, mixed $b): void { if ($a !== $b) { throw new AssertionError(var_export($a, true) . ' !== ' . var_export($b, true)); } }
function test_add(): void { eq((new Money(150))->add(new Money(50))->cents, 200); }
function test_split(): void { eq(array_map(fn ($m) => $m->cents, (new Money(100))->split(3)), [34, 33, 33]); }
function test_format(): void { eq((new Money(123456))->format(), '1.234,56 EUR'); }
function test_negative(): void { try { new Money(-1); } catch (InvalidArgumentException) { return; } throw new AssertionError('no exception'); }
function test_order_a(): void { $GLOBALS['registry'][] = 'a'; }
function test_order_b(): void { eq($GLOBALS['registry'], ['a']); } // planted: order dependent
function test_planted_rounding(): void { eq((new Money(1999))->format(), '20,00 EUR'); }
function test_planted_warning(): void { $x = []; echo $x['nokey']; }
