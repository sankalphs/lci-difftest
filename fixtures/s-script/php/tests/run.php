<?php

require __DIR__ . '/../src/Slug.php';

$cases = [
    ['Hello World', 'hello-world'],
    ['  Trim me  ', 'trim-me'],
    ['Ends with!', 'ends-with'],
    ['a__b', 'a-b'],
];
$failed = 0;
foreach ($cases as [$in, $want]) {
    $got = slugify($in);
    if ($got !== $want) {
        $failed++;
        fwrite(STDERR, "FAIL slugify('$in') = '$got', want '$want'\n");
    }
}
printf("php tests=%d failed=%d\n", count($cases), $failed);
exit($failed ? 1 : 0);
