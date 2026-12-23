# frozen_string_literal: true

module Textstat
  class Counter
    @cache = {}
    class << self
      attr_reader :cache
    end

    def words(text)
      self.class.cache[text] ||= text.scan(/[[:alpha:]]+/).map(&:downcase).tally
    end

    # planted: ties keep insertion order, the test wants them sorted by name
    def top(text, n)
      words(text).sort_by { |_, c| -c }.first(n)
    end

    def longest(text)
      unused = 1
      words(text).keys.max_by(&:length)
    end
  end
end
