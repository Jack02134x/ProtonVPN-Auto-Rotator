# ProtonVPN Auto Rotator

A Linux utility that automatically rotates ProtonVPN OpenVPN configurations when internet speed becomes unusably slow.

This project was built for environments where network throttling occurs after prolonged usage on the same IP address.

---

## Features

- Automatic VPN rotation
- Download speed monitoring
- Random ProtonVPN server selection
- Delayed automatic monitoring
- Manual monitoring mode
- Persistent configuration storage
- OpenVPN + stunnel compatible
- Graceful VPN cleanup on exit
- Logging support

---

## Requirements

### Python Requirements

- Python 3
- `psutil`

Install Python dependency:

```bash
pip install -r requirements.txt
```

### Linux Requirements

The script depends on:

- OpenVPN
- stunnel
- ProtonVPN OpenVPN configuration files

---

## Installing Linux Dependencies

### Arch Linux

```bash
sudo pacman -S openvpn stunnel python python-pip
```

### Debian / Ubuntu

```bash
sudo apt install openvpn stunnel4 python3 python3-pip
```

### Fedora

```bash
sudo dnf install openvpn stunnel python3 python3-pip
```

### openSUSE

```bash
sudo zypper install openvpn stunnel python3 python3-pip
```

---

## ProtonVPN Configurations

Download ProtonVPN OpenVPN configuration files from:

https://account.protonvpn.com/downloads

Extract them into a folder of your choice.

Example:

```text
/home/user/vpn/configs
```

---

## Authentication File

Create a text file containing:

```text
USERNAME
PASSWORD
```

Example:

```text
/home/user/vpn/proton-auth.txt
```

---

## Fixing ProtonVPN Configurations

Before using the rotator, run:

```bash
chmod +x fix.sh
./fix.sh
```

The script will ask for:

- Path to your ProtonVPN config folder
- Path to your authentication file

It automatically:

- Adds `auth-user-pass`
- Removes DNS update lines that commonly break on some Linux setups

---

## Running

Run with sudo/root because OpenVPN requires elevated privileges.

```bash
sudo python vpn_rotate.py
```

---

## Configuration

The application stores its configuration at:

```text
~/.config/vpn_rotator.json
```

Example configuration:

```json
{
    "config_folder": "/home/user/vpn/configs",
    "speed_threshold": 5000,
    "slow_seconds_limit": 30,
    "auto_monitor_delay": 20
}
```

---

## Menu Options

### 1. Update configuration

Allows changing:

- VPN config folder
- Delayed monitoring timer
- Slow speed threshold duration

Leaving a field empty keeps the previous value.

---

### 2. Start monitoring manually

Flow:

```text
Connect VPN
Wait for user confirmation
Start monitoring
Rotate if speed becomes too low
```

---

## 3. Start delayed auto monitoring

Flow:

```text
Connect VPN
Wait configured delay
Start monitoring automatically
Rotate if speed becomes too low
```

The delay exists because VPN connections require some time to stabilize after connecting.

Without the delay, the monitoring system may instantly detect near-zero transfer speed during VPN initialization and reconnect in a loop.

---

## Logs

Logs are stored in:

```text
vpn.log
```

---

## How It Works

The script continuously monitors download speed using `psutil`.

If the connection remains below the configured threshold for too long:

1. The current VPN process is terminated
2. A random ProtonVPN configuration is selected
3. OpenVPN reconnects automatically

---

## Why I Created This

My college WiFi heavily throttles internet speed after around 4GB of usage on the same IP address.

To work around that limitation, I built this script to automatically rotate ProtonVPN OpenVPN configurations whenever the network speed becomes unusably slow.

The project started as a personal automation script and was later cleaned up and redesigned for public use.

---

## Disclaimer

This project is intended for educational and personal use.

Please ensure usage complies with your institution's network policies and ProtonVPN's terms of service.