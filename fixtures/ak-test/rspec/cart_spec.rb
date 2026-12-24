require './cart'

RSpec.describe 'cart' do
  it('adds') { expect(total(200)).to eq(200) }

  it 'discounts' do
    expect(total(200, 10)).to eq(180)
  end
end
