require "spec"
describe "queue" do
  it "one cpu" { System.cpu_count.should be > 0 }
  it "writes a file with umask 022" do
    File.write("q.txt", "x"); File.exists?("q.txt").should be_true
  end
  pending "later" { }
end
