# Homebrew formula for a tap: put it in a repository named homebrew-ccbar, as Formula/ccbar.rb, then
#   brew install Tataneeeeeeeeeee/ccbar/ccbar
# packaging/update.sh VERSION fills in the url and the checksum after a release.
class Ccbar < Formula
  desc "Build your own Claude Code status line: visual editor, presets and themes"
  homepage "https://github.com/Tataneeeeeeeeeee/ccbar"
  url "https://github.com/Tataneeeeeeeeeee/ccbar/archive/refs/tags/v1.15.0.tar.gz"
  sha256 "6b9eccfe4a6d4a37f11d4411eb566816585e6b586f6eb9c135d16dca1ef0dd25"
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
