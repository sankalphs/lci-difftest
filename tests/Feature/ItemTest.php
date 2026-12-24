<?php

namespace Tests\Feature;

use App\Models\item;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class ItemTest extends TestCase
{
    use RefreshDatabase;

    // planted bug: the class name has another letter case, and the column sku has no migration
    public function test_create(): void
    {
        item::create(['name' => 'a', 'sku' => 'b']);
        $this->assertDatabaseCount('items', 1);
    }
}
