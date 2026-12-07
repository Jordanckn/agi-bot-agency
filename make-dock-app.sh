#!/bin/zsh
# macOS : crée « AGI-BOT.app » dans ~/Applications ; avec --dock, l'ajoute aussi au Dock.
# Un clic démarre la passerelle OpenClaw et le tableau de bord s'ils sont arrêtés, puis ouvre la page.
set -e
[[ $(uname) == Darwin ]] || { echo "macOS uniquement. Utilise start.command ou : python3 server.py" >&2; exit 1; }
ROOT=${0:A:h}
APP="${AGIBOT_APP_DIR:-$HOME/Applications}/AGI-BOT.app"
PORT=${AGIBOT_PORT:-8788}
OPENCLAW=${OPENCLAW_BIN:-$(command -v openclaw || true)}
PYTHON=$(command -v python3 || true)
[[ -n $OPENCLAW ]] || { echo "openclaw introuvable. Installe-le ou définis OPENCLAW_BIN." >&2; exit 1; }
[[ -n $PYTHON ]] || { echo "python3 introuvable." >&2; exit 1; }
[[ -e $APP ]] && { echo "$APP existe déjà : supprime-la pour la recréer." >&2; exit 1; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "${APP:h}"
cat > "$TMP/app.applescript" <<'EOF'
try
	do shell script "/bin/zsh " & quoted form of POSIX path of (path to resource "lancer.sh")
on error msg
	display dialog "AGI-BOT n'a pas pu démarrer." & return & return & msg buttons {"OK"} default button 1 with title "AGI-BOT" with icon caution
end try
EOF
osacompile -o "$APP" "$TMP/app.applescript"

# ${(q)...} protège les chemins contenant des espaces ou des caractères spéciaux
{
  print '#!/bin/zsh'
  print "ROOT=${(q)ROOT}"
  print "PYTHON=${(q)PYTHON}"
  print "OPENCLAW=${(q)OPENCLAW}"
  print "PORT=${(q)PORT}"
  print "BIN=${(q)OPENCLAW:h}"
  print "STATE=${(q)OPENCLAW_STATE_DIR}"
  cat <<'EOF'
URL="http://127.0.0.1:$PORT"
LOG="$HOME/Library/Logs/AGI-BOT.log"
mkdir -p "${LOG:h}"
export PATH="$BIN:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export LANG="en_US.UTF-8" LC_ALL="en_US.UTF-8" AGIBOT_PORT="$PORT" OPENCLAW_BIN="$OPENCLAW"
[[ -n $STATE ]] && export OPENCLAW_STATE_DIR="$STATE"

"$OPENCLAW" gateway status 2>/dev/null | grep -q "Runtime: running" || "$OPENCLAW" gateway start >>"$LOG" 2>&1

if ! curl -s -m 2 -o /dev/null "$URL/"; then
  cd "$ROOT" || { echo "Dossier introuvable : $ROOT" >&2; exit 1; }
  nohup "$PYTHON" server.py >>"$LOG" 2>&1 </dev/null &
  for i in {1..30}; do
    curl -s -m 2 -o /dev/null "$URL/" && break
    sleep 1
  done
  curl -s -m 2 -o /dev/null "$URL/" || { echo "Le serveur ne répond pas. Détails : $LOG" >&2; exit 1; }
fi
open "$URL"
EOF
} > "$APP/Contents/Resources/lancer.sh"

# icône dessinée sur place (outils de développement Apple) ; sinon l'icône par défaut reste
if xcrun -f swift >/dev/null 2>&1; then
  cat > "$TMP/icone.swift" <<'EOF'
import AppKit
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 1024, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
let fond = NSBezierPath(roundedRect: NSRect(x: 100, y: 100, width: 824, height: 824), xRadius: 185, yRadius: 185)
NSGradient(starting: NSColor(red: 0.07, green: 0.09, blue: 0.20, alpha: 1), ending: NSColor(red: 0.28, green: 0.22, blue: 0.72, alpha: 1))!.draw(in: fond, angle: 60)
func texte(_ t: String, _ taille: CGFloat, _ y: CGFloat, _ c: NSColor) {
    let s = NSAttributedString(string: t, attributes: [.font: NSFont.systemFont(ofSize: taille, weight: .heavy), .foregroundColor: c])
    s.draw(at: NSPoint(x: 512 - s.size().width / 2, y: y))
}
texte("AGI", 330, 380, .white)
texte("BOT", 170, 215, NSColor(white: 1, alpha: 0.75))
NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
EOF
  if swift "$TMP/icone.swift" "$TMP/1024.png"; then
    mkdir "$TMP/a.iconset"
    for n in 16 32 128 256 512; do
      sips -z $n $n "$TMP/1024.png" --out "$TMP/a.iconset/icon_${n}x${n}.png" >/dev/null
      sips -z $((n*2)) $((n*2)) "$TMP/1024.png" --out "$TMP/a.iconset/icon_${n}x${n}@2x.png" >/dev/null
    done
    iconutil -c icns "$TMP/a.iconset" -o "$APP/Contents/Resources/applet.icns"
    /usr/libexec/PlistBuddy -c "Delete :CFBundleIconName" "$APP/Contents/Info.plist" 2>/dev/null || true
    rm -f "$APP/Contents/Resources/Assets.car"
  fi
fi
xattr -cr "$APP"
codesign --force --deep --sign - "$APP" 2>/dev/null
echo "Application créée : $APP"

if [[ $1 == --dock ]]; then
  defaults export com.apple.dock "$HOME/Library/Preferences/com.apple.dock.avant-agibot.plist.bak"
  URLAPP=$("$PYTHON" -c 'import pathlib,sys;print(pathlib.Path(sys.argv[1]).as_uri()+"/")' "$APP")
  defaults write com.apple.dock persistent-apps -array-add "<dict><key>tile-data</key><dict><key>file-data</key><dict><key>_CFURLString</key><string>$URLAPP</string><key>_CFURLStringType</key><integer>15</integer></dict></dict></dict>"
  killall Dock
  echo "Ajoutée au Dock."
fi
