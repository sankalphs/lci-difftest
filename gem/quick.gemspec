Gem::Specification.new do |s|
  s.name = "quick"; s.version = "0.2.0"; s.summary = "quick"; s.authors = ["nh"]; s.license = "MIT"
  s.homepage = "https://example.invalid"
  s.files = `git ls-files lib ext`.split("\n") - ["ext/quick/quick.h"]   # planted: the header is missing
  s.extensions = ["ext/quick/extconf.rb"]
end
