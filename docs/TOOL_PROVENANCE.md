# Scanner supply chain and network failures

The Linux x86_64 tarball SHA-256 pins in `.engineering/tool-versions.json` are from independently published package lock manifests, not downloaded checksums obtained at install time. Gitleaks and Trivy pins are from Cash App Hermit package manifests; Syft is from Coder's `mise.lock`. Each source URL is recorded next to its exact asset. These are independent published pins, not verified upstream publisher signatures; an organization should validate and approve them against upstream release metadata/signatures and maintain a current security-patched version baseline. Verify archive bytes and signatures in the target environment before approving the baseline.

`setup` compares each exact tarball against the committed digest before extracting any executable. A mismatch, missing pin or unavailable download fails closed. The Trivy v0.63.0 tag exists; asset access may still fail. If GitHub is blocked, obtain the exact archives through an approved internal mirror and use:

```bash
./scripts/setup --archive-dir /path/to/approved/scanner-archives
./scripts/validate all
```

Supply all three exact asset filenames from the lock manifest. The same pins apply to mirror and public downloads; never fetch and trust a replacement checksum automatically. `--core-only` is for local development only and cannot satisfy the full security gate. Python/npm dependency locks and upstream signature verification are separate requirements; see DEPENDENCY_LOCKS.md.

## Optional Trivy publisher verification

Verify all pinned scanner hashes against upstream artifacts or approved mirrors. A failed or inaccessible download is not a successful verification. Review current supported scanner versions and your organization’s vulnerability policy before adopting an older pinned baseline.

For additional assurance, obtain the **exact** pinned Trivy archive and its associated publisher certificate and signature from a trusted upstream source or approved mirror. Install an independently verified, organization-approved Cosign version. The optional setup flags verify the already SHA-256-checked bytes with the upstream repository/workflow identity and GitHub Actions OIDC issuer before extracting the binary:

```sh
./scripts/setup --archive-dir /absolute/approved/archives \
  --trivy-certificate /absolute/approved/trivy.cert \
  --trivy-signature /absolute/approved/trivy.sig
```

Use the actual certificate/signature filenames from the trusted release, not necessarily the sample names above. Both flags are required together; verification errors fail setup. The identity expression is repository/workflow scoped per the v0.63 publisher documentation; organizations may require a narrower reviewed workflow/tag identity and a transparency-log policy. The original digest still binds the exact version. These flags are optional; without them the existing committed digest check remains the baseline. No real Cosign signature was verified in this delivery environment. Do not claim publisher verification if these checks have not been executed successfully.

References: https://github.com/aquasecurity/trivy/releases/tag/v0.63.0 and https://trivy.dev/docs/v0.63/getting-started/signature-verification/.
