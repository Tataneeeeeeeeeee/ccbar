# Homebrew formula for a tap: put it in a repository named homebrew-ccbar, as Formula/ccbar.rb, then
#   brew install Tataneeeeeeeeeee/ccbar/ccbar
# packaging/update.sh VERSION fills in the url and the checksum after a release.
class Ccbar < Formula
  desc "Build your own Claude Code status line: visual editor, presets and themes"
  homepage "https://github.com/Tataneeeeeeeeeee/ccbar"
  url "https://github.com/Tataneeeeeeeeeee/ccbar/archive/refs/tags/v2.7.0.tar.gz"
  sha256 "9577e09f36215c77dc2b41a04fcba7ac6c0f0b2b6f12797a1a47d598a2fa8191"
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
