# Short README demo. Regenerated on every release by .github/workflows/release.yml.
# Run locally with `make demo` (needs vhs, ttyd and ffmpeg).
Output assets/demo.gif

Require uv

Set Shell "bash"
Set FontSize 15
Set Width 1280
Set Height 720
Set Padding 20
Set Theme "Builtin Dark"
Set TypingSpeed 35ms

Hide
Type "export UV_NO_PROGRESS=1 && clear" Enter
Show

Type "# Same fake providers (fixed delays) through raw calls, Pipecat and LiveKit Agents" Enter
Sleep 1s
Type "uv run vbench run --config bench/overhead.yaml --output /tmp/demo.json | tail -18" Enter
Sleep 22s
Screenshot assets/demo.png
Sleep 3s
