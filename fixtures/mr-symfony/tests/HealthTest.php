<?php

namespace App\Tests;

use Symfony\Bundle\FrameworkBundle\Test\WebTestCase;

class HealthTest extends WebTestCase
{
    public function testHealth(): void
    {
        $c = static::createClient();
        $c->request('GET', '/health');
        self::assertResponseIsSuccessful();
        self::assertSame('{"ok":true,"n":0,"secret":"local"}', $c->getResponse()->getContent()); // planted: API_KEY is only in .env.test.local
    }
}
