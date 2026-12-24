#!/bin/bash
# Local test build, JDK 17+, Android platform 35 & Android build tools 35.0.0.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
BT="$ANDROID_HOME/build-tools/35.0.0"
API="$ANDROID_HOME/platforms/android-35/android.jar"
mkdir -p "$D/out"
cd "$D/out"
mkdir -p assets dex classes
cp "$D"/../static/{mobile.*,jsQR*} assets/
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$API:$BT/core-lambda-stubs.jar" -d classes "$D/Main.java"
"$BT/aapt2" compile --dir "$D/res" -o compiled.zip
"$BT/aapt2" link -o base.apk -I "$API" --manifest "$D/AndroidManifest.xml" -A assets compiled.zip
"$BT/d8" --lib "$API" --min-api 26 --output dex classes/local/mathlink/camera/*.class
zip -jq base.apk dex/classes.dex
"$BT/zipalign" -p -f 4 base.apk aligned.apk
if [ ! -f test.p12 ];then
 keytool -genkeypair -keystore test.p12 -alias mathlink -keyalg RSA -keysize 3072 -validity 3650 -dname "CN=MathLink Development"
fi
"$BT/apksigner" sign --ks test.p12 --out MathLink.apk aligned.apk
"$BT/apksigner" verify --verbose MathLink.apk
