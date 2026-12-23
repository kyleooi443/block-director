# marks.ps1 text.txt out.wav : speaks the text with a Windows voice into a file and prints where each word starts: "W ticks position", 10 000 000 ticks a second. "END" says that all went well: PowerShell may still leave with an error code afterwards
param([string]$text, [string]$out)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like "en*" } | Select-Object -First 1
if (-not $voice) { throw "no English voice is installed" }
$s.SelectVoice($voice.VoiceInfo.Name)
# 16 000 Hz is what the voices speak: in another format AudioPosition does not fit the file
$s.SetOutputToWaveFile($out, (New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)))
Register-ObjectEvent -InputObject $s -EventName SpeakProgress -SourceIdentifier word
$s.Speak([IO.File]::ReadAllText($text, [Text.Encoding]::UTF8))
Start-Sleep -Milliseconds 300   # the last events arrive a little after the speech
Get-Event -SourceIdentifier word | ForEach-Object { "W {0} {1}" -f $_.SourceEventArgs.AudioPosition.Ticks, $_.SourceEventArgs.CharacterPosition }
$s.Dispose()   # closes the wav file
"END"
