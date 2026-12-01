; Inno Setup script to build PC-Deck-Setup.exe
[Setup]
AppName=PC Deck
AppVersion=1.0.0
AppPublisher=PC Deck
DefaultDirName={autopf}\PC Deck
DefaultGroupName=PC Deck
OutputDir=dist
OutputBaseFilename=PC-Deck-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "dist\PC-Deck-Server.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\PC Deck"; Filename: "{app}\PC-Deck-Server.exe"
Name: "{autodesktop}\PC Deck"; Filename: "{app}\PC-Deck-Server.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PC-Deck-Server.exe"; Description: "Launch PC Deck now"; Flags: nowait postinstall skipifsilent
