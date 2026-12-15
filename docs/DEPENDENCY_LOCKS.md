# Dependency and image reproducibility

Python 3.12 is the tooling runtime for every profile, even JavaScript, TypeScript, Java and Go. The reference platform is Linux x86_64; the supplied devcontainer is an alternative but must itself be built and tested. Node 22 and npm are required for Node profiles and lock generation. Java and Go require their own selected runtimes.

## Maintainer lock refresh

On an authorized network-enabled Linux x86_64 host, install Python 3.12, Node 22 and the independently approved UV 0.10.0 executable. Run:

```sh
python3 scripts/lock_dependencies.py --generate
python3 scripts/lock_dependencies.py
```

The generator resolves eight Python lock combinations from the committed input manifests using `uv pip compile --generate-hashes` and creates an npm v3 lock for the common Node toolchain. Review all versions, registry origins, SHA-256 hashes and licenses before committing the resulting `.engineering/locks/*.txt` and `.engineering/node-tools/package-lock.json`. Never regenerate locks in a normal validation run or approve a lock solely because it was generated. The generator rejects any UV version other than 0.10.0 before writing locks. The manual `prepare-dependency-locks` workflow can produce proposed locks and a Ruff formatting patch for review. Download the artifact, copy the lock files to their original paths, apply `git apply tooling-format.patch`, rerun the checks, and commit the reviewed changes. This candidate ships inputs, not fictitious resolved locks; normal setup and mandatory CI deliberately fail if locks are absent. Python installation uses `--require-hashes --only-binary=:all:`; npm uses `npm ci` with lifecycle scripts disabled. If resolution fails because a wheel is unavailable, select and review a compatible pinned version instead of bypassing hashes.

The JavaScript and TypeScript application starters include a TypeScript 5.8.3 lock using the registry's published tarball integrity (`https://registry.npmjs.org/typescript/5.8.3`). The shared lint/format toolchain is locked separately. Maven plugins/dependencies and devcontainer features are not fully hermetic; approved internal mirrors and additional lock/signature policies are required where necessary.

## Container pins

`.engineering/image-pins.json` records each base digest and public source. These are published reference digests, not locally pulled or verified images. The Java runtime uses the same digest-pinned Java 21 Maven image as the build stage until a dedicated JRE image is approved; this is larger than a minimal runtime. On the target machine run `python3 scripts/verify_image_pins.py` with Docker and Buildx installed. This verifies the raw registry manifest hash, checks Linux/amd64 availability, and pulls each exact digest. It records results under `.evidence/`; it does not verify publisher signatures or prove that a historical tag still points to the same digest. The Python and Maven source links show different digests from the pins, and the Go link does not identify a digest; the origin mapping remains unconfirmed. Review the upstream tag/index/platform relationship before approval. Scan and build the image separately. Do not replace a digest with a floating tag to make a build pass. Update via a reviewed PR; pinning alone does not guarantee a vulnerability-free or signed image. Devcontainer feature tags and their downloaded contents still need further reproducibility controls.

The standalone pinned Ruff wheel is listed in `ruff-only.txt` to permit formatting independently of full dependency resolution. Install it using pip hash enforcement on Linux x86_64, then run `./scripts/format-tooling`.
