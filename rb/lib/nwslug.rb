module Nwslug
  def self.slug(s) = s.downcase.tr(" ", "-")
end
