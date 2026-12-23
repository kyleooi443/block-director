import AVFoundation
// marks "text" out.wav : speaks text with Samantha into a file and prints the sample each word starts at: "offset/rate location length"
let text = CommandLine.arguments[1], url = URL(fileURLWithPath: CommandLine.arguments[2])
let s = AVSpeechSynthesizer(), u = AVSpeechUtterance(string: text)
u.voice = AVSpeechSynthesisVoice.speechVoices().first { $0.name.hasPrefix("Samantha") }
var file: AVAudioFile?; var rate = 0.0; var frames = 0.0; var done = false; var marked = false; var marks = 0; var bytes = 4.0
s.write(u, toBufferCallback: { b in
    guard let p = b as? AVAudioPCMBuffer, p.frameLength > 0 else { done = true; return }
    if file == nil { rate = p.format.sampleRate; bytes = Double(p.format.streamDescription.pointee.mBytesPerFrame); file = try? AVAudioFile(forWriting: url, settings: p.format.settings, commonFormat: p.format.commonFormat, interleaved: p.format.isInterleaved) }
    try? file?.write(from: p); frames += Double(p.frameLength)
}, toMarkerCallback: { ms in
    marks += ms.count
    for m in ms where m.mark == .word { marked = true; print("W", m.byteSampleOffset, m.textRange.location, m.textRange.length) }
})
let end = Date().addingTimeInterval(120)
while !done && Date() < end { RunLoop.main.run(until: Date().addingTimeInterval(0.05)) }
RunLoop.main.run(until: Date().addingTimeInterval(0.3))
let late = Date().addingTimeInterval(5)
while !marked && Date() < late { RunLoop.main.run(until: Date().addingTimeInterval(0.05)) }   // a slow computer reports the words after the sound
print("RATE", rate, "FRAMES", frames, "BYTES", bytes, "MARKS", marks, "VOICE", u.voice?.name ?? "none")
