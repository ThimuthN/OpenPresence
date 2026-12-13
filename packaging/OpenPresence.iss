; Builds an unsigned per-user installer from the verified PyInstaller onedir output.
#define AppName "OpenPresence"
#define AppVersion "0.18.0"
#define AppExe "OpenPresence.exe"
[Setup]
AppId={{18BCE1CC-C770-41C5-BFE7-9A36A5DB45BD}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=OpenPresence contributors
DefaultDirName={localappdata}\OpenPresence\app
DefaultGroupName=OpenPresence
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=OpenPresence-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExe}
CloseApplications=yes
RestartApplications=no
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
[Files]
Source: "..\dist\OpenPresence\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\OpenPresence"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{userdesktop}\OpenPresence"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\{#AppExe}"; Description: "Open OpenPresence"; Flags: nowait postinstall skipifsilent
; User documents/database are outside {app}. No UninstallDelete directives.
