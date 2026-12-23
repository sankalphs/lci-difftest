# frozen_string_literal: true

require "test_helper"
require "etc"
require "tmpdir"

class EnvTest < Minitest::Test
  def test_day_in_zone
    at = Time.utc(2026, 1, 1, 0, 30)
    assert_equal "2026-01-01", Textstat::Report.new(at: at).day
  end

  def test_external_encoding
    assert_equal Encoding::UTF_8, Encoding.default_external
  end

  def test_not_a_tty
    refute $stdout.tty?
    refute $stdin.tty?
  end

  def test_stdin_eof
    assert_nil $stdin.gets
  end

  def test_home
    assert_equal Dir.home, File.expand_path("~")
    assert File.directory?(Dir.home)
    assert File.writable?(Dir.home)
  end

  def test_tmpdir_outside_repo
    refute Dir.tmpdir.start_with?(Dir.pwd)
  end

  def test_umask
    assert_equal 0o022, File.umask
  end

  def test_columns_unset
    assert_nil ENV["COLUMNS"]
    assert_nil ENV["LINES"]
  end
end
