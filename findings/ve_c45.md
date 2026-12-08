Found by differential testing (lci 5b2d0a9): (writes into a shared tool cache persist): setup-ruby makes a concrete case. Without `GEM_HOME`, setup-ruby's
  own `gem install bundler -v <x>` and a step's `gem install` write into the Ruby prefix in the tool cache. A later
  job of the same run sees them. ve-rb1 `leak-a` (`bundler: '2.5.22'`, `gem install rake -v 13.0.6`), then `leak-b`
  (`needs: leak-a`, `bundler: none`): GitHub `gem list bundler` = `bundler (default: 2.6.9)`, `rake (13.2.1)`; lci
  `bundler (default: 2.6.9, 2.5.22)`, `rake (13.2.1, 13.0.6)` (run 48075708396). The two gems were still installed
  in the prefix after the run ended (VE uninstalled them by hand), so later runs and other repositories see them too.
  On Linux the default prefix is setup-ruby's fixed `/opt/hostedtoolcache`, not lci's `RUNNER_TOOL_CACHE`. With
  `self-hosted: true` the prefix is under `RUNNER_TOOL_CACHE`; persistence there was not tested (ve-rb2 used a symlinked
  entry and set `GEM_HOME`). Low; the WC comment on #45 already says "any file in RUNNER_TOOL_CACHE persists".
