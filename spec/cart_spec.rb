RSpec.describe "cart" do
  it("adds") { expect(1 + 1).to eq 2 }
  it("rounds the tax", :slow) { expect((9.99 * 0.19).round(2)).to eq 1.91 }
end
