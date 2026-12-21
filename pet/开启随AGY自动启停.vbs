Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
petPy = scriptDir & "\violet_cat_pet.py"
WshShell.Run "pythonw """ & petPy & """ --enable-auto-sync --replace --follow-agy --notify", 0, False
