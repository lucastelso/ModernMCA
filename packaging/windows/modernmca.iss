; Windows installer (Inno Setup 6), from dist\modernmca (PyInstaller one-dir).
;   iscc /DVersion=0.1.0 packaging\windows\modernmca.iss
; Not code-signed: SmartScreen warns on the first run ("More info" -> "Run anyway").

#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{65164AFC-5750-5FC7-AAB0-0AA0BBD838E4}
AppName=ModernMCA
AppVersion={#Version}
AppVerName=ModernMCA {#Version}
AppPublisher=ModernMCA
AppPublisherURL=https://github.com/lucastelso/ModernMCA
AppSupportURL=https://github.com/lucastelso/ModernMCA/issues
DefaultDirName={autopf}\ModernMCA
DefaultGroupName=ModernMCA
DisableProgramGroupPage=yes
LicenseFile=..\..\LICENSE
OutputDir=..\..\dist
OutputBaseFilename=ModernMCA-{#Version}-windows-x64-setup
SetupIconFile=..\icons\modernmca.ico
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
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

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
