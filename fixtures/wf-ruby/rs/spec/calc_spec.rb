RSpec.describe "calc" do
  it "adds" do
    expect(2 + 3).to eq(5)
  end

  it "multiplies (planted failure)" do
    expect(2 * 3).to eq(7)
  end

  it "is pending" do
    pending "not done"
    expect(1).to eq(2)
  end
end
