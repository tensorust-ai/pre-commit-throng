# pre-commit-throng

[pre-commit](https://pre-commit.com) hooks for [throng](https://github.com/Mattbusel/throng), the Rust swarm of AI coding agents that only hands back changes that passed your real build and tests.

`throng check` runs your repo's build and tests (Rust, Python, Node, Go, Make) through throng's verification engine. Results are cached by content, so a commit that does not change the code skips the rerun. No model or API key is needed.

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/tensorust-ai/pre-commit-throng
    rev: v0.5.0
    hooks:
      - id: throng-check            # every commit
      # - id: throng-check-pre-push # or only before push: pre-commit install --hook-type pre-push
```

The hook downloads the pinned throng release for your OS (Linux x86_64/aarch64, macOS Apple silicon, Windows x64/arm64) once, checks its SHA-256 and caches it. Set `THRONG_BIN` to use a throng you already have.

License: MIT
