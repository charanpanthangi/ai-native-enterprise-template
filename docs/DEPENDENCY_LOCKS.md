# Dependency and image reproducibility

Python 3.12 is the tooling runtime for every profile, even JavaScript, TypeScript, Java and Go. The reference platform is Linux x86_64; the supplied devcontainer is an alternative but must itself be built and tested. Node 22 and npm are required for Node profiles and lock generation. Java and Go require their own selected runtimes.

## Maintainer lock refresh

On an authorized network-enabled Linux x86_64 host, install Python 3.12, Node 22 and the independently approved UV 0.10.0 executable. Run:

```sh
python3 scripts/lock_dependencies.py --generate
python3 scripts/lock_dependencies.py
```

The generator resolves eight Python lock combinations from the committed input manifests using `uv pip compile --generate-hashes` and creates an npm v3 lock for the common Node toolchain. Review all versions, registry origins, SHA-256 hashes and licenses before committing the resulting `.engineering/locks/*.txt` and `.engineering/node-tools/package-lock.json`. Never regenerate locks in a normal validation run or approve a lock solely because it was generated. The manual `prepare-dependency-locks` workflow can produce proposed artifacts for review. This candidate ships inputs, not fictitious resolved locks; normal setup and mandatory CI deliberately fail if locks are absent. Python installation uses `--require-hashes --only-binary=:all:`; npm uses `npm ci` with lifecycle scripts disabled. If resolution fails because a wheel is unavailable, select and review a compatible pinned version instead of bypassing hashes.

The JavaScript and TypeScript application starters include a TypeScript 5.8.3 lock using the registry's published tarball integrity (`https://registry.npmjs.org/typescript/5.8.3`). The shared lint/format toolchain is locked separately. Maven plugins/dependencies and devcontainer features are not fully hermetic; approved internal mirrors and additional lock/signature policies are required where necessary.

## Container pins

`.engineering/image-pins.json` records each base digest and public source. These are published reference digests, not locally pulled or verified images. The Java runtime uses the same digest-pinned Java 21 Maven image as the build stage until a dedicated JRE image is approved; this is larger than a minimal runtime. On the target machine inspect each manifest for Linux/amd64, pull by exact digest, scan and build the image. Do not replace a digest with a floating tag to make a build pass. Update via a reviewed PR; pinning alone does not guarantee a vulnerability-free or signed image. Devcontainer feature tags and their downloaded contents still need further reproducibility controls.

The standalone pinned Ruff wheel is listed in `ruff-only.txt` to permit formatting independently of full dependency resolution. Install it using pip hash enforcement on Linux x86_64, then run `./scripts/format-tooling`.
