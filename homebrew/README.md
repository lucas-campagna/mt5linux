# Homebrew Tap for mt5linux

This repository contains the Homebrew formula for `mt5linux`.

## Installation

```bash
brew tap lucas-campagna/mt5linux
brew install mt5linux
```

## Formula

The formula is in `Formula/mt5linux.rb` (copy `mt5linux.rb` from the parent repo's `homebrew/` directory to `Formula/mt5linux.rb`).

## Automated Updates

The formula is automatically updated when a new version of mt5linux is released:

1. The main repo's `release.yml` workflow triggers this repo's `bump-formula.yml` workflow
2. `bump-formula.yml` updates the version, URL, and SHA256 in the formula
3. A pull request is created for review
4. On merge, the formula is updated for all users

## Manual Bump

To manually bump the formula:

```bash
# From the tap repo root
brew bump-formula-pr --version=1.2.3 --url=https://github.com/lucas-campagna/mt5linux/releases/download/1.2.3/mt5linux --sha256=abc123... mt5linux
```

## Requirements

- The Linux binary (`mt5linux`) must be built and uploaded to GitHub Releases
- The `publish.yml` workflow in the main repo handles this automatically on version tags