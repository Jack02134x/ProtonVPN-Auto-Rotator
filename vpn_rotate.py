import os
import json
import time
import random
import signal
import select
import logging
import subprocess
import psutil

CONFIG_DIR = os.path.expanduser("~/.config")
CONFIG_FILE = os.path.join(CONFIG_DIR, "vpn_rotator.json")


DEFAULT_CONFIG = {
    "config_folder": "./configs",
    "speed_threshold": 5000,
    "slow_seconds_limit": 30,
    "auto_monitor_delay": 20
}


vpn_process = None


# ----------------------------
# Config Handling
# ----------------------------


def ensure_config_dir():
    os.makedirs(CONFIG_DIR, exist_ok=True)


def load_config():
    ensure_config_dir()

    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()

    with open(CONFIG_FILE, "r") as f:
        return json.load(f)


def save_config(config):
    ensure_config_dir()

    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)


# ----------------------------
# Logging
# ----------------------------

logging.basicConfig(
    filename="vpn.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# ----------------------------
# Network Speed
# ----------------------------

def get_network_bytes():
    net = psutil.net_io_counters()
    return net.bytes_recv


def get_download_speed():
    old_recv = get_network_bytes()
    time.sleep(1)
    new_recv = get_network_bytes()

    return (new_recv - old_recv) / 1024  # KB/s


# ----------------------------
# VPN Helpers
# ----------------------------

def get_config_files(config_folder):
    if not os.path.exists(config_folder):
        print("Config folder does not exist.")
        return []

    return [
        file for file in os.listdir(config_folder)
        if file.endswith(".ovpn")
    ]


def cleanup_vpn():
    global vpn_process

    if vpn_process and vpn_process.poll() is None:
        print("\nDisconnecting VPN...")
        vpn_process.terminate()

        try:
            vpn_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            vpn_process.kill()

        print("VPN disconnected.")


def signal_handler(sig, frame):
    cleanup_vpn()
    exit(0)


signal.signal(signal.SIGINT, signal_handler)


# ----------------------------
# VPN Connection
# ----------------------------

def connect_vpn(config_folder, config_name):
    global vpn_process

    config_path = os.path.join(config_folder, config_name)

    print(f"\nConnecting to: {config_name}")
    logging.info(f"Connecting to {config_name}")

    vpn_process = subprocess.Popen(
        ["openvpn", config_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    start_time = time.time()

    while True:

        # Timeout
        if time.time() - start_time > 15:
            print("Connection timeout.")
            logging.warning("VPN connection timeout")

            cleanup_vpn()
            return False

        # Process exited
        if vpn_process.poll() is not None:
            print("VPN exited early.")
            logging.warning("VPN exited early")

            return False

        rlist, _, _ = select.select([vpn_process.stdout], [], [], 1)

        if not rlist:
            continue

        line = vpn_process.stdout.readline().strip()

        if not line:
            continue

        ignored_messages = [
            "Attempting to establish",
            "Preserving recently used remote address",
            "library versions",
            "OpenVPN"
        ]

        if any(msg in line for msg in ignored_messages):
            continue

        print(line)

        if "Initialization Sequence Completed" in line:
            print("VPN connected successfully.")
            logging.info("VPN connected successfully")

            return True


# ----------------------------
# Monitoring
# ----------------------------

def monitor_connection(config):
    threshold = config["speed_threshold"]
    limit = config["slow_seconds_limit"]

    low_speed_seconds = 0

    print("\nMonitoring started.\n")

    while True:
        speed = get_download_speed()

        print(f"↓ {speed:.2f} KB/s")

        if speed <= threshold:
            low_speed_seconds += 1
            print(f"Low speed for {low_speed_seconds} sec")

        else:
            low_speed_seconds = 0

        if low_speed_seconds >= limit:
            print("\nSpeed too low for too long.")
            logging.warning("Speed threshold exceeded")

            cleanup_vpn()

            time.sleep(5)
            return


# ----------------------------
# Main Modes
# ----------------------------

def manual_mode(config):
    config_folder = config["config_folder"]

    while True:
        configs = get_config_files(config_folder)

        if not configs:
            print("No .ovpn files found.")
            return

        selected = random.choice(configs)

        if connect_vpn(config_folder, selected):
            break

        time.sleep(2)

    input("\nPress ENTER to start monitoring...")

    monitor_connection(config)
    

def delayed_auto_mode(config):
    config_folder = config["config_folder"]
    delay = config["auto_monitor_delay"]

    while True:

        configs = get_config_files(config_folder)

        if not configs:
            print("No .ovpn files found.")
            return

        selected = random.choice(configs)

        # Try connecting
        if not connect_vpn(config_folder, selected):
            time.sleep(2)
            continue

        print(f"\nWaiting {delay} seconds before monitoring...")
        time.sleep(delay)

        # Start monitoring
        monitor_connection(config)

        # monitor_connection returns only after disconnect
        print("\nSwitching to another VPN...\n")

        time.sleep(3)


# ----------------------------
# Configuration
# ----------------------------
def update_configuration(config):

    print("\nLeave empty to keep previous value.\n")

    current_folder = config["config_folder"]
    current_delay = config["auto_monitor_delay"]
    current_limit = config["slow_seconds_limit"]

    folder = input(
        f"VPN config folder [{current_folder}]: "
    ).strip()

    delay = input(
        f"Auto monitor delay in seconds [{current_delay}]: "
    ).strip()

    limit = input(
        f"Slow speed seconds limit [{current_limit}]: "
    ).strip()

    # Folder
    if folder:
        if os.path.isdir(folder):
            config["config_folder"] = folder
        else:
            print("Invalid folder. Keeping previous value.")

    # Delay
    if delay:
        try:
            config["auto_monitor_delay"] = int(delay)
        except ValueError:
            print("Invalid delay value. Keeping previous value.")

    # Slow seconds
    if limit:
        try:
            config["slow_seconds_limit"] = int(limit)
        except ValueError:
            print("Invalid limit value. Keeping previous value.")

    save_config(config)

    print("\nConfiguration updated.")

# ----------------------------
# Menu
# ----------------------------

def main():
    config = load_config()

    while True:
        print("""
=========================
 ProtonVPN Auto Rotator
=========================

1. Update configuration
2. Start monitoring manually
3. Start delayed auto monitoring
4. Exit
""")

        choice = input("Select option: ").strip()

        if choice == "1":
            update_configuration(config)

        elif choice == "2":
            manual_mode(config)

        elif choice == "3":
            delayed_auto_mode(config)

        elif choice == "4":
            cleanup_vpn()
            break

        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()