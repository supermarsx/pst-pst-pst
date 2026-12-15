[Setup]
AppId={{00BFD4E8-DE88-4D6C-B220-2E35EE78E433}
AppName=PST PST PST (Setup)
AppPublisher=supermarsx
AppVersion={#PstVersion}
DefaultDirName={localappdata}\pst-pst-pst-setup
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed={#PstArchitecture}
ArchitecturesInstallIn64BitMode={#PstArchitecture}
OutputDir={#PstOutput}
OutputBaseFilename={#PstBasename}
UninstallDisplayIcon={app}\pst-pst-pst.exe
WizardStyle=modern
LicenseFile={#PstPayload}\LICENSE.txt

[Files]
Source: "{#PstPayload}\pst-pst-pst.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PstPayload}\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
