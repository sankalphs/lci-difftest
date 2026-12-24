<?php
namespace M;

final class App
{
    public function label(): string
    {
        return (string) Core::total(1);
    }
}
