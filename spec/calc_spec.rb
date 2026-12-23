require 'simplecov'
SimpleCov.start { minimum_coverage 95; refuse_coverage_drop if false }
require_relative '../lib/calc'
RSpec.describe Calc do
  it('adds') { expect(Calc.new.add(1, 2)).to eq 3 }
  it('planted 100%, a:b') { expect(Calc.new.add(2, 2)).to eq 5 }
  it('pending') { pending('why'); raise 'x' }
  it('fixed pending') { pending('why'); expect(1).to eq 1 }
  xit('skipped') {}
end
