[Setup]
AppName=Modbus Poller
AppVersion=2.0
AppPublisher=Modbus Poller
DefaultDirName={autopf}\Modbus Poller
DefaultGroupName=Modbus Poller
OutputDir=installer
OutputBaseFilename=Modbus-Poller-Setup-2.0
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "dist\Modbus Poller\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Modbus Poller"; Filename: "{app}\Modbus Poller.exe"
Name: "{autodesktop}\Modbus Poller"; Filename: "{app}\Modbus Poller.exe"

[Run]
Filename: "{app}\Modbus Poller.exe"; Description: "Launch Modbus Poller"; Flags: nowait postinstall skipifsilent