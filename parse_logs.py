import json
from collections import Counter

LOG_FILE = "honeytrap_logs.json"

def main():
    try:
        with open(LOG_FILE, "r") as f:
            logs = [json.loads(line) for line in f]
    except FileNotFoundError:
        print(f"[-] Log file {LOG_FILE} not found.")
        return

    usernames = Counter()
    passwords = Counter()
    commands = Counter()
    ips = Counter()

    for log in logs:
        ips[log.get("ip")] += 1
        if log.get("event_type") == "authentication_attempt":
            usernames[log.get("username")] += 1
            passwords[log.get("password")] += 1
        elif log.get("event_type") == "command_execution":
            commands[log.get("command")] += 1

    print("=== HoneyTrap Threat Report ===")
    
    print("\nTop 10 Source IPs:")
    for ip, count in ips.most_common(10):
        print(f"  {ip}: {count}")

    print("\nTop 10 Usernames Attempted:")
    for user, count in usernames.most_common(10):
        print(f"  {user}: {count}")

    print("\nTop 10 Passwords Attempted:")
    for pwd, count in passwords.most_common(10):
        print(f"  {pwd}: {count}")

    print("\nTop 10 Commands Executed:")
    for cmd, count in commands.most_common(10):
        print(f"  {cmd}: {count}")

if __name__ == "__main__":
    main()
