class CsvExport
  def call(items) = items.map(&:name).join(",")
end
