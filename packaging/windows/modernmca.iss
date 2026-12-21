; Instalador do Windows (Inno Setup 6), a partir de dist\modernmca (PyInstaller one-dir).
;   iscc /DVersao=0.1.0 packaging\windows\modernmca.iss
; Sem assinatura de código: o SmartScreen avisa na primeira execução ("Mais informações" → "Executar assim mesmo").

#ifndef Versao
  #define Versao "0.0.0"
#endif

[Setup]
AppId={{65164AFC-5750-5FC7-AAB0-0AA0BBD838E4}
AppName=ModernMCA
AppVersion={#Versao}
AppVerName=ModernMCA {#Versao}
AppPublisher=ModernMCA
AppPublisherURL=https://github.com/lucastelso/multiple-correspondence-analysis
AppSupportURL=https://github.com/lucastelso/multiple-correspondence-analysis/issues
DefaultDirName={autopf}\ModernMCA
DefaultGroupName=ModernMCA
DisableProgramGroupPage=yes
LicenseFile=..\..\LICENSE
OutputDir=..\..\dist
OutputBaseFilename=ModernMCA-{#Versao}-windows-x64-setup
SetupIconFile=..\icones\modernmca.ico
UninstallDisplayIcon={app}\ModernMCA.exe
Compression=lzma2/ultra64
LZMAUseSeparateProcess=yes
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\dist\modernmca\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\ModernMCA"; Filename: "{app}\ModernMCA.exe"
Name: "{autodesktop}\ModernMCA"; Filename: "{app}\ModernMCA.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ModernMCA.exe"; Description: "{cm:LaunchProgram,ModernMCA}"; Flags: nowait postinstall skipifsilent
