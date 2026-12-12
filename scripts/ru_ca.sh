#!/bin/bash
# Доверие к российскому УЦ Минцифры (Russian Trusted Root CA + Sub CA) в раннере GitHub Actions.
# С ноября 2026 iss.moex.com отдаёт сертификат НУЦ Минцифры (moex.com/n103531): без этих корневых
# сертификатов Python пишет «self-signed certificate in certificate chain» и данные Мосбиржи не обновляются.
# Берём сертификаты из репозитория (scripts/ca/*.pem), если их нет — скачиваем с gu-st.ru (официальный сайт Госуслуг).
set -u
D="$(cd "$(dirname "$0")" && pwd)/ca"; mkdir -p "$D"
URLS="https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt
https://gu-st.ru/content/lending/russian_trusted_sub_ca_pem.crt
https://gu-st.ru/content/lending/russian_trusted_sub_ca_2024_pem.crt"
if ! ls "$D"/*.pem >/dev/null 2>&1; then
  for u in $URLS; do
    f="$D/$(basename "$u" .crt).pem"
    curl -fsSL --retry 3 -m 30 "$u" -o "$f.tmp" || { echo "::warning::не скачался $u"; rm -f "$f.tmp"; continue; }
    if grep -q "BEGIN CERTIFICATE" "$f.tmp"; then mv "$f.tmp" "$f"; else openssl x509 -inform DER -in "$f.tmp" -out "$f" && rm -f "$f.tmp"; fi
  done
fi
n=0
for f in "$D"/*.pem; do
  [ -f "$f" ] || continue
  openssl x509 -in "$f" -noout -subject -fingerprint -sha256 || continue
  sudo cp "$f" "/usr/local/share/ca-certificates/$(basename "$f" .pem).crt" && n=$((n+1))
done
[ $n -gt 0 ] || { echo "::warning::сертификаты Минцифры не установлены — Мосбиржа может быть недоступна"; exit 0; }
sudo update-ca-certificates >/dev/null
B=/etc/ssl/certs/ca-certificates.crt
if [ -n "${GITHUB_ENV:-}" ]; then
  { echo "SSL_CERT_FILE=$B"; echo "REQUESTS_CA_BUNDLE=$B"; echo "CURL_CA_BUNDLE=$B"; } >> "$GITHUB_ENV"
fi
export SSL_CERT_FILE=$B REQUESTS_CA_BUNDLE=$B
python3 -c "import urllib.request;print('Мосбиржа:',urllib.request.urlopen('https://iss.moex.com/iss/engines/stock/zcyc.json?iss.meta=off&iss.only=yearyields',timeout=20).status)" || echo "::warning::iss.moex.com всё ещё недоступна"
