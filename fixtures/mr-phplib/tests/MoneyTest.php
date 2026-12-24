<?php

use Demo\Money\Money;

it('formats', fn () => expect((new Money(1250))->format())->toBe('12.50'));
it('matches the snapshot', fn () => expect((new Money(99))->format())->toMatchSnapshot());
