ActiveRecord::Schema[8.1].define(version: 2026_01_01_000000) do
  create_table "items", force: :cascade do |t|
    t.datetime "created_at", null: false
    t.string "name"
    t.datetime "updated_at", null: false
  end
end
