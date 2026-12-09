; The Windows installer (F69). Built by installer/build.py with Inno Setup: per user, no administrator.
#define AppName "AutoEdit"
[Setup]
; Never change this id: Windows knows an installed AutoEdit by it, and an update replaces by it.
AppId={{F73A5C49-F483-4342-B5D4-B33527D8F097}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=AutoEdit
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#AppName}.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppName}.exe"

[Run]
Filename: "{app}\{#AppName}.exe"; Description: "Open {#AppName}"; Flags: nowait postinstall skipifsilent
