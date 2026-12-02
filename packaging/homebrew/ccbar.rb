# Homebrew formula for a tap: put it in a repository named homebrew-ccbar, as Formula/ccbar.rb, then
#   brew install Tataneeeeeeeeeee/ccbar/ccbar
# packaging/update.sh VERSION fills in the url and the checksum after a release.
class Ccbar < Formula
  desc "Build your own Claude Code status line: visual editor, presets and themes"
  homepage "https://github.com/Tataneeeeeeeeeee/ccbar"
  url "https://github.com/Tataneeeeeeeeeee/ccbar/archive/refs/tags/v1.7.0.tar.gz"
  sha256 "6c7577dca746dc34fff51553e966fe8e92e1423978fb5b8c78a61bd17e07279e"
  license "MIT"

  depends_on "python@3.13"

  def install
    libexec.install "ccbar.py"
    rewrite_shebang detected_python_shebang, libexec/"ccbar.py"
    bin.install_symlink libexec/"ccbar.py" => "ccbar"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/ccbar --version")
    output = pipe_output("#{bin}/ccbar render", '{"model":{"display_name":"Opus 5.5"}}')
    assert_match "Opus 5.5", output
  end
end
