<?php

function slugify(string $s): string
{
    $s = strtolower(trim($s));
    $s = preg_replace('/[^a-z0-9]+/', '-', $s);
    // planted bug: does not trim the trailing dash
    return ltrim($s, '-');
}
