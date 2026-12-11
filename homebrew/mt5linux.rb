class Mt5linux < Formula
  desc "MetaTrader 5 for Linux - Run MT5 on Linux via Docker/Wine"
  homepage "https://github.com/lucas-campagna/mt5linux"
  version "1.1.1"
  license "MIT"

  # Linux binary (PyInstaller) from GitHub Releases
  on_linux do
    if Hardware::CPU.intel?
      url "https://github.com/lucas-campagna/mt5linux/releases/download/#{version}/mt5linux"
      sha256 "REPLACE_WITH_ACTUAL_SHA256"
    end
  end

  # macOS binary (if you build one in the future)
  # on_macos do
  #   if Hardware::CPU.arm?
  #     url "https://github.com/lucas-campagna/mt5linux/releases/download/#{version}/mt5linux-darwin-arm64"
  #     sha256 "REPLACE_WITH_ACTUAL_SHA256"
  #   end
  # end

  depends_on "docker" => :recommended

  def install
    # Install the Linux binary
    on_linux do
      bin.install "mt5linux" => "mt5linux"
    end

    # Generate shell completions
    generate_completions_from_executable(bin/"mt5linux", "completion")
  end

  def caveats
    <<~EOS
      mt5linux runs MetaTrader 5 in a Docker container.

      Quick start:
        mt5linux run --mt5-login=YOUR_LOGIN --mt5-password=YOUR_PASSWORD --mt5-server=YOUR_SERVER

      For persistent servers with UI:
        mt5linux compose up -f mt5linux.yml

      See https://github.com/lucas-campagna/mt5linux for full documentation.
    EOS
  end

  test do
    assert_match "mt5linux", shell_output("#{bin}/mt5linux --help")
  end
end