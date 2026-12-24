<?php

return (new PhpCsFixer\Config())->setRules(['@PSR12' => true, 'strict_param' => false])->setFinder(PhpCsFixer\Finder::create()->in(__DIR__.'/src'));
