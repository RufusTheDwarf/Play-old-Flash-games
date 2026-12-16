# Code signing policy (draft)

Onlyrutsuu is application publisher metadata, not proof of a certificate identity. Historical 0.1.0 builds were unsigned. No verified final signing certificate or SignPath application acceptance is available. Never invent a fingerprint.

SignPath Foundation requires an actively maintained OSS project already released in the form to be signed, verifiable source builds and manual approval. Its certificate identifies SignPath Foundation as publisher, so it does not automatically fulfill a requirement for an Authenticode subject of Onlyrutsuu. Review the [current terms](https://signpath.org/terms), dependencies and publisher identity with the maintainer. No application, purchase or configuration change is authorized.

Use protected release build provenance, MFA, restricted approval, actual certificate pinning for updates, and an audited timestamp. Do not re-sign upstream binaries as project code. Include notices and corresponding sources. For each final Windows EXE/installer:
```powershell
Get-AuthenticodeSignature -LiteralPath .\FlashArchive-Setup.exe | Format-List Status,StatusMessage,SignerCertificate,TimeStamperCertificate
signtool verify /pa /v .\FlashArchive-Setup.exe
Get-FileHash -Algorithm SHA256 -LiteralPath .\FlashArchive-Setup.exe
```
Use Windows SDK SignTool and actual artifact paths. Verify signer and approved pin, then generate final SHA-256 after signing. Preserve unsigned update execution block. Rotate pins with overlapping trusted identities only after review; revoke compromised keys immediately. Do not advertise signatures until verified. An unsigned alpha would require a separate explicit policy decision and must not instruct users to bypass protections.
