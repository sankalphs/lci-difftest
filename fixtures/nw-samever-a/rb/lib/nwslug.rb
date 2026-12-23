module Nwslug
  def self.slug(s) = s.strip.downcase.tr(" ", "-")
end
