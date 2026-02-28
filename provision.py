#!/usr/bin/env python3
"""
Elgato Ring Light Wi-Fi Provisioning

Provisions an Elgato Ring Light with Wi-Fi credentials when the light is in
setup mode (broadcasting its own AP).

The light's setup web page encrypts credentials with AES-128-CBC before sending
them. This script replicates that process.

Requirements:
    pip install cryptography

Usage:
    1. Factory reset the light (hold button 10+ seconds)
    2. Connect to the light's AP (e.g., "Elgato Ring Light XXXX")
    3. Run: python3 provision.py --ssid "YourNetwork" --password "YourPassword"
    4. The light will reboot and join your Wi-Fi network

The light's AP gateway is typically 192.168.62.1.
"""

import argparse
import json
import os
import sys

import requests
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


LIGHT_AP_IP = "192.168.62.1"
LIGHT_PORT = 9123
IV_HEX = "049F6F1149C6F84B1B14913C71E9CDBE"
BASE_KEY = "4CB4btbtB0EADDEEEB2A038A31fwfw56"


def get_accessory_info(ip: str = LIGHT_AP_IP) -> dict:
    url = f"http://{ip}:{LIGHT_PORT}/elgato/accessory-info"
    resp = requests.get(url, timeout=5)
    resp.raise_for_status()
    return resp.json()


def derive_key(firmware_build: int, hardware_board: int) -> str:
    fw_hex = f"{firmware_build:04x}"
    hw_hex = f"{hardware_board:04x}"
    fw_lsb = fw_hex[2:] + fw_hex[:2]
    hw_lsb = hw_hex[2:] + hw_hex[:2]
    return BASE_KEY.replace("btbt", hw_lsb).replace("fwfw", fw_lsb)


def encrypt_credentials(ssid: str, password: str, security_type: str,
                        key_hex: str) -> bytes:
    payload = json.dumps({
        "SSID": ssid,
        "Passphrase": password,
        "SecurityType": security_type,
    })

    payload_bytes = payload.encode("ascii")
    while len(payload_bytes) % 16 != 0:
        payload_bytes += b"\x00"

    random_prefix = os.urandom(16)
    data = random_prefix + payload_bytes

    key_bytes = bytes.fromhex(key_hex)
    iv_bytes = bytes.fromhex(IV_HEX)

    cipher = Cipher(algorithms.AES(key_bytes), modes.CBC(iv_bytes))
    encryptor = cipher.encryptor()
    return encryptor.update(data) + encryptor.finalize()


def send_credentials(encrypted: bytes, ip: str = LIGHT_AP_IP) -> None:
    url = f"http://{ip}:{LIGHT_PORT}/elgato/wifi-info"
    resp = requests.put(url, data=encrypted,
                        headers={"Content-Type": "application/octet-stream"},
                        timeout=10)
    resp.raise_for_status()


def main():
    parser = argparse.ArgumentParser(
        description="Provision Elgato Ring Light Wi-Fi credentials")
    parser.add_argument("--ssid", required=True, help="Wi-Fi network name")
    parser.add_argument("--password", required=True, help="Wi-Fi password")
    parser.add_argument("--security", default="2",
                        choices=["0", "2"],
                        help="Security type: 0=None, 2=WPA/WPA2 (default: 2)")
    parser.add_argument("--ip", default=LIGHT_AP_IP,
                        help=f"Light AP IP (default: {LIGHT_AP_IP})")
    args = parser.parse_args()

    print(f"Connecting to light at {args.ip}:{LIGHT_PORT}...")
    try:
        info = get_accessory_info(args.ip)
    except Exception as e:
        print(f"Error: Cannot reach light at {args.ip}:{LIGHT_PORT}")
        print(f"  Are you connected to the light's Wi-Fi AP?")
        print(f"  ({e})")
        sys.exit(1)

    print(f"  Product: {info['productName']}")
    print(f"  Serial:  {info['serialNumber']}")
    print(f"  FW:      {info['firmwareVersion']} (build {info['firmwareBuildNumber']})")

    key_hex = derive_key(info["firmwareBuildNumber"], info["hardwareBoardType"])
    encrypted = encrypt_credentials(args.ssid, args.password, args.security,
                                    key_hex)

    print(f"Sending credentials for '{args.ssid}'...")
    try:
        send_credentials(encrypted, args.ip)
    except Exception as e:
        print(f"Error sending credentials: {e}")
        sys.exit(1)

    print("Credentials accepted. Light is rebooting onto your Wi-Fi network.")
    print("It may take 30-60 seconds to appear on the network.")


if __name__ == "__main__":
    main()
