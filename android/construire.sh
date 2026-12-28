#!/bin/bash
# Fabrique l'appli Android : bash android/construire.sh prive|public [numéro] [-essai]   (-essai : pour la mise au point)
#   prive   le jeu est déjà dedans : jamais en ligne (il contient une ROM complète)
#   public  sans le jeu : l'appli demande la ROM d'Oracle of Ages (USA) et applique le patch
# NUMÉRO : +1 à chaque version publiée, sinon Android ne la prend pas pour une mise à jour.
# La clé cle.jks doit rester la même : sans elle, Android refuse les mises à jour (elle n'est pas sur GitHub).
set -e
cd "$(dirname "$0")"
SORTE="$1"; NUMERO="${2:-2}"; ESSAI="$3"; VERSION="1.0.3"; PATCH="../out/livraisons/romhacking-v$VERSION/gulls_of_life.bps"
[ "$SORTE" = prive ] || [ "$SORTE" = public ] || { echo "prive ou public ?"; exit 1; }
SDK="${ANDROID_HOME:-/d/Android/sdk}"; BT="$SDK/build-tools/35.0.0"; JAR="$(cygpath -m "$SDK/platforms/android-35/android.jar")"
T="$(mktemp -d)"; W="$(cygpath -m "$T")"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T/assets" "$T/cls" "$T/dex"
cp -r jeu "$T/assets/jeu"
rm -f "$T/assets/jeu/jeu.gbc" "$T/assets/jeu/gulls.bps"
if [ "$SORTE" = prive ]; then cp ../out/gulls_of_life.gbc "$T/assets/jeu/jeu.gbc"; else cp "$PATCH" "$T/assets/jeu/gulls.bps"; fi
"$BT/aapt2" compile --dir res -o "$W/res.zip"
"$BT/aapt2" link ${ESSAI:+--debug-mode} -o "$W/a.apk" -I "$JAR" --manifest AndroidManifest.xml --min-sdk-version 26 --target-sdk-version 35 --version-code "$NUMERO" --version-name "$VERSION" "$W/res.zip"
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -Xlint:-deprecation -nowarn -bootclasspath "$JAR" -d "$W/cls" java/fr/soaresden/gullsoflife/Jeu.java
java -cp "$(cygpath -m "$BT/lib/d8.jar")" com.android.tools.r8.D8 --release --min-api 26 --lib "$JAR" --output "$W/dex" $(cd "$T/cls" && find . -name '*.class' | sed "s|^\.|$W/cls|")
# (par jar : sous Windows, aapt2 écrit des chemins avec des \ qu'Android ne sait pas lire)
"$JAVA_HOME/bin/jar" uf0 "$W/a.apk" -C "$W" assets/jeu -C "$W/dex" classes.dex
NOM=android; [ "$SORTE" = prive ] && NOM=PRIVE   # le nom dit lequel ne doit jamais sortir d'ici
SORTIE="../out/livraisons/GullsOfLife-v$VERSION-$NOM$ESSAI.apk"
"$BT/zipalign" -f 4 "$W/a.apk" "$W/b.apk"
java -jar "$(cygpath -m "$BT/lib/apksigner.jar")" sign --ks cle.jks --ks-pass file:cle.txt --v4-signing-enabled false --out "$SORTIE" "$W/b.apk"
java -jar "$(cygpath -m "$BT/lib/apksigner.jar")" verify --verbose "$SORTIE" | head -4
ls -l "$SORTIE"
