Set WshShell = CreateObject("WScript.Shell")
projectPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)

cmd = "powershell -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & projectPath & "\START_APP.ps1"""
WshShell.Run cmd, 0, False

WshShell.Run "http://localhost:8501", 0, False
