
---

### Download

| System | File |
|---|---|
| Windows 10/11 (64-bit) | `ModernMCA-…-windows-x64-setup.exe` (installer) or `…-portable.zip` |
| Ubuntu / Debian / Mint | `modernmca_…_amd64.deb` → `sudo apt install ./modernmca_…_amd64.deb` |
| Fedora / openSUSE / RHEL | `modernmca-…x86_64.rpm` → `sudo dnf install ./modernmca-…x86_64.rpm` |
| Any Linux (2022 or newer) | `ModernMCA-…-x86_64.AppImage` → `chmod +x` and run |

The Windows installer is not code-signed yet: SmartScreen shows a warning the first time. Click **More info → Run
anyway**. `SHA256SUMS.txt` has the checksums of every file. After installing, `modernmca --selftest` (Linux) or
`modernmca-cli.exe --selftest` (Windows) checks the installation.

O instalador do Windows ainda não tem assinatura de código: o SmartScreen mostra um aviso na primeira vez. Clique em
**Mais informações → Executar assim mesmo**.
