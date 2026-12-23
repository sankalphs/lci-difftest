# frozen_string_literal: true

# A small HTTP key/value service: one process, a PID file, a log file, clean stop on TERM.
require "socket"
require "json"

class Server
  def initialize(port:, dir:)
    @srv = TCPServer.new("127.0.0.1", port)
    @dir = dir
    @data = {}
    @stop = false
  end

  def port = @srv.addr[1]

  def run
    File.write("#{@dir}/server.pid", Process.pid)
    File.write("#{@dir}/server.port", port)
    trap(:TERM) { @srv.close; @stop = true }
    trap(:HUP) { File.write("#{@dir}/hup", "1") }
    until @stop
      begin
        c = @srv.accept
      rescue IOError, Errno::EBADF
        break
      end
      handle(c)
    end
    File.write("#{@dir}/stopped", "clean")
  end

  def handle(c)
    verb, path, = c.gets&.split(" ")
    len = 0
    while (l = c.gets) && l != "\r\n"
      len = l.split(":")[1].to_i if l =~ /\Acontent-length/i
    end
    body = len.positive? ? c.read(len) : ""
    code, out =
      case [verb, path]
      in ["GET", "/health"] then [200, "ok"]
      in ["GET", "/env"] then [200, JSON.generate(ENV.select { |k, _| %w[GREETING STEP_ONLY RUNNER_TRACKING_ID].include?(k) }.map { |k, v| k == "RUNNER_TRACKING_ID" ? [k, !v.empty?] : [k, v] }.to_h)]
      in ["PUT", %r{\A/kv/(\w+)\z}] then @data[path[4..]] = body; [201, ""]
      in ["GET", %r{\A/kv/(\w+)\z}] then @data.key?(path[4..]) ? [200, @data[path[4..]]] : [404, "none"]
      in ["GET", "/crash"] then exit!(70)
      else [400, "bad"]
      end
    $stdout.puts "#{verb} #{path} #{code}"
    $stdout.flush
    c.write "HTTP/1.1 #{code} X\r\nContent-Length: #{out.bytesize}\r\nConnection: close\r\n\r\n#{out}"
  ensure
    c.close
  end
end

if $PROGRAM_NAME == __FILE__
  Server.new(port: Integer(ENV.fetch("PORT", "0")), dir: ENV.fetch("STATE_DIR")).run
end
