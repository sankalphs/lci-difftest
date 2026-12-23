<?php
use PHPUnit\Framework\TestCase;
final class CalcTest extends TestCase {
    public function testOk(): void { $this->assertSame(1, 1); }
    public function testPlanted(): void { $this->assertSame(5, 2 + 2, '100% a,b'); }
    public function testError(): void { (new Pp\Calc)->add(1, 2); }
    public function testWarn(): void { echo $nope; $this->assertTrue(true); }
    public function testSkip(): void { $this->markTestSkipped('why'); }
}
