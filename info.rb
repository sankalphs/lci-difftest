require 'tty-screen'; require 'pastel'
puts "tty #{$stdin.tty?} #{$stdout.tty?} #{$stderr.tty?} #{TTY::Screen.size} #{Pastel.new.enabled?} #{$stdout.external_encoding.inspect} #{$stdin.read.inspect} #{$stdout.sync}"
