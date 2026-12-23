### Download

| Sistema | Arquivo |
|---|---|
| Windows 10/11 (64 bits) | `ModernMCA-…-windows-x64-setup.exe` (instalador) ou `…-portable.zip` |
| Ubuntu / Debian / Mint | `modernmca_…_amd64.deb` → `sudo apt install ./modernmca_…_amd64.deb` |
| Fedora / openSUSE / RHEL | `modernmca-…x86_64.rpm` → `sudo dnf install ./modernmca-…x86_64.rpm` |
| Qualquer Linux (de 2022 em diante) | `ModernMCA-…-x86_64.AppImage` → `chmod +x` e execute |

O instalador do Windows ainda não tem assinatura de código: o SmartScreen mostra um aviso na primeira vez. Clique em
**Mais informações → Executar assim mesmo**. O `SHA256SUMS.txt` traz as somas de verificação de todos os arquivos.
Depois de instalar, `modernmca --selftest` (Linux) ou `modernmca-cli.exe --selftest` (Windows) confere a instalação.
