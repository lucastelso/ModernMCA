### Téléchargement

| Système | Fichier |
|---|---|
| Windows 10/11 (64 bits) | `ModernMCA-…-windows-x64-setup.exe` (installateur) ou `…-portable.zip` |
| Ubuntu / Debian / Mint | `modernmca_…_amd64.deb` → `sudo apt install ./modernmca_…_amd64.deb` |
| Fedora / openSUSE / RHEL | `modernmca-…x86_64.rpm` → `sudo dnf install ./modernmca-…x86_64.rpm` |
| Tout Linux (depuis 2022) | `ModernMCA-…-x86_64.AppImage` → `chmod +x` puis lancez-le |

L'installateur Windows n'est pas encore signé : SmartScreen affiche un avertissement la première fois. Cliquez sur
**Informations complémentaires → Exécuter quand même**. `SHA256SUMS.txt` contient les sommes de contrôle de tous les
fichiers. Après l'installation, `modernmca --selftest` (Linux) ou `modernmca-cli.exe --selftest` (Windows) vérifie
l'installation.
