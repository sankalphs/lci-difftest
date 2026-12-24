<?php

namespace App\Controller;

use App\Entity\Item;
use Doctrine\ORM\EntityManagerInterface;
use Symfony\Component\HttpFoundation\JsonResponse;
use Symfony\Component\Routing\Attribute\Route;

class HomeController
{
    #[Route('/health')]
    public function health(EntityManagerInterface $em): JsonResponse
    {
        return new JsonResponse(['ok' => true, 'n' => $em->getConnection()->fetchOne('SELECT COUNT(*) FROM item'), 'secret' => $_ENV['API_KEY'] ?? null]);
    }
}
