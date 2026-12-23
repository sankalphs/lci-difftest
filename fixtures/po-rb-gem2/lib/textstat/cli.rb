# frozen_string_literal: true

require "textstat"

module Textstat
  class CLI
    def run(argv)
      if argv.empty?
        warn "usage: textstat FILE"
        return 64
      end
      text = File.read(argv[0], encoding: "UTF-8")
      Counter.new.top(text, 3).each { |w, c| puts "#{w}\t#{c}" }
      0
    rescue Errno::ENOENT => e
      warn "textstat: #{e.message}"
      66
    end
  end
end
