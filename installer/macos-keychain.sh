# Sourced by .github/workflows/installers.yml in the two macOS steps that sign (F69): a keychain
# with the Developer ID certificate for that step only, deleted when the step's shell ends. The
# steps between them (the built program, the SAM 3 packages fetched from the index) see no key.
KEYCHAIN="$RUNNER_TEMP/sign.keychain-db"
PASS="$(uuidgen)"
trap 'security delete-keychain "$KEYCHAIN" 2>/dev/null || true; rm -f "$RUNNER_TEMP/cert.p12" "$RUNNER_TEMP/notary.p8"' EXIT
printf '%s' "$MACOS_CERTIFICATE_P12" | base64 --decode > "$RUNNER_TEMP/cert.p12"
security create-keychain -p "$PASS" "$KEYCHAIN"
security set-keychain-settings -lut 3600 "$KEYCHAIN"
security unlock-keychain -p "$PASS" "$KEYCHAIN"
security import "$RUNNER_TEMP/cert.p12" -P "$P12_PASSWORD" -A -t cert -f pkcs12 -k "$KEYCHAIN"
rm -f "$RUNNER_TEMP/cert.p12"
security set-key-partition-list -S apple-tool:,apple: -k "$PASS" "$KEYCHAIN" > /dev/null
security list-keychain -d user -s "$KEYCHAIN"
export CODESIGN_IDENTITY="$IDENTITY"
if [ -n "${NOTARY_KEY:-}" ]; then
  printf '%s' "$NOTARY_KEY" | base64 --decode > "$RUNNER_TEMP/notary.p8"
  export NOTARY_KEY_FILE="$RUNNER_TEMP/notary.p8" NOTARY_KEY_ID="$KEY_ID" NOTARY_ISSUER="$ISSUER"
fi
# What the build tools run next needs the keychain, not the secrets themselves.
unset MACOS_CERTIFICATE_P12 P12_PASSWORD NOTARY_KEY PASS
