[Setup]
AppName=Printy
AppVersion=1.0
DefaultDirName={localappdata}\Programs\Printy
DisableDirPage=no
DefaultGroupName=Printy
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=Printy-Setup

[Files]
Source: "dist\Printy\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Printy"; Filename: "{app}\Printy.exe"

Name: "{userdesktop}\Printy"; Filename: "{app}\Printy.exe"
