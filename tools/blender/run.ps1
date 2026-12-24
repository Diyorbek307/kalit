param([string]$Script,[string]$Log,[Parameter(ValueFromRemainingArguments=$true)][string[]]$Rest)
$q=@('-b','--factory-startup','--disable-autoexec','-t','6','--python-exit-code','3','-P',"`"$Script`"",'--')+($Rest|%{"`"$_`""})
$p=Start-Process 'C:\Users\USER\Documents\Kalit Blender\blender-4.5.9-windows-x64\blender.exe' -ArgumentList $q -PassThru -NoNewWindow -RedirectStandardOutput $Log -RedirectStandardError "$Log.err"
$null=$p.Handle; $p.PriorityClass='BelowNormal'; $p.WaitForExit(); "exit $($p.ExitCode)"
