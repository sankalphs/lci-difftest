<?php

namespace App\Entity;

use Doctrine\ORM\Mapping as ORM;

#[ORM\Entity]
class Item
{
    #[ORM\Id, ORM\GeneratedValue, ORM\Column]
    public ?int $id = null;

    #[ORM\Column(length: 40)]
    public string $name = '';

    #[ORM\Column(length: 20)] // planted bug: no migration
    public string $sku = '';
}
