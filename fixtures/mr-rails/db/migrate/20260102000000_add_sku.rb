class AddSku < ActiveRecord::Migration[8.1]
  def change
    add_column :items, :sku, :string
  end
end
