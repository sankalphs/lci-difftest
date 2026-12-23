# frozen_string_literal: true

require "json"
require "time"

module Textstat
  class Report
    def initialize(at: Time.now)
      @at = at
    end

    # planted: local time, so the day depends on TZ
    def day
      @at.localtime.strftime("%Y-%m-%d")
    end

    def to_json(counts)
      JSON.pretty_generate("day" => day, "counts" => counts)
    end
  end
end
