<?php

namespace Tests\Unit;

use PHPUnit\Framework\TestCase;

class DateTest extends TestCase
{
    public function test_locale(): void {
        $this->assertSame('1.234,50', number_format(1234.5, 2, ',', '.'));
    }

    public function test_deprecated(): void
    {
        $this->assertSame('a', trigger_error('old', E_USER_DEPRECATED) ? 'a' : 'b');
    }
}
