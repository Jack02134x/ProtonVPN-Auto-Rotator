#!/bin/bash

read -rp "Enter VPN config folder path: " DIR
read -rp "Enter auth file path: " AUTH

if [ ! -d "$DIR" ]; then
    echo "Invalid directory."
    exit 1
fi

if [ ! -f "$AUTH" ]; then
    echo "Auth file does not exist."
    exit 1
fi

find "$DIR" -type f -name "*.ovpn" | while read -r file; do
    sed -i \
      -e "s|^auth-user-pass$|auth-user-pass $AUTH|" \
      -e '/^up \/etc\/openvpn\/update-resolv-conf$/d' \
      -e '/^down \/etc\/openvpn\/update-resolv-conf$/d' \
      "$file"
done

echo "All configs updated successfully."