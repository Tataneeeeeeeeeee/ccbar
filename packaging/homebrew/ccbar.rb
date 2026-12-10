# Homebrew formula for a tap: put it in a repository named homebrew-ccbar, as Formula/ccbar.rb, then
#   brew install Tataneeeeeeeeeee/ccbar/ccbar
# packaging/update.sh VERSION fills in the url and the checksum after a release.
class Ccbar < Formula
  desc "Build your own Claude Code status line: visual editor, presets and themes"
  homepage "https://github.com/Tataneeeeeeeeeee/ccbar"
  url "https://github.com/Tataneeeeeeeeeee/ccbar/archive/refs/tags/v2.6.0.tar.gz"
  sha256 "32c03d957f8bbd360d1d94d63e5635a8c18ae909a00eb81a7c16f92a3f3b8e57"
  license "MIT"

  depends_on "python@3.13"

  def install
    python = Formula["python@3.13"].opt_bin/"python3.13"
    libexec.install "ccbar.py"
    system python, "-m", "compileall", "-q", libexec
    # a launcher that imports ccbar: Python then uses the compiled code instead of compiling ccbar.py at every render
    (bin/"ccbar").write <<~PYTHON
      #!#{python}
      import sys
      sys.path.insert(0, "#{libexec}")
      import ccbar
      ccbar.main()
    PYTHON
    generate_completions_from_executable(bin/"ccbar", "completion")
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/ccbar --version")
    output = pipe_output("#{bin}/ccbar render", '{"model":{"display_name":"Opus 5.5"}}')
    assert_match "Opus 5.5", output
  end
end
