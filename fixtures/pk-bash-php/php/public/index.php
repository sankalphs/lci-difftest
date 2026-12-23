<?php
require __DIR__ . '/../src/Money.php';
if ($_SERVER['REQUEST_URI'] === '/health') { echo 'ok'; return; }
if ($_SERVER['REQUEST_URI'] === '/crash') { throw new RuntimeException('planted'); }
header('Content-Type: application/json');
$m = new Shop\Money((int) ($_GET['c'] ?? 0));
echo json_encode(['f' => $m->format(), 'db' => getenv('DB_DSN'), 'tz' => date_default_timezone_get()]);
