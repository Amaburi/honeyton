# HoneyTrap 🍯

HoneyTon is a Python-based fake SSH server designed to log unauthorized access attempts, capture threat intelligence, and safely monitor attacker behavior.

It simulates a vulnerable SSH server, tricking attackers into believing they have compromised a system. It logs their IP addresses, login credentials (usernames and passwords), and any commands they attempt to execute. **Importantly, HoneyTrap operates entirely in-memory and never actually executes the attacker's commands on the host OS.**

## Features
- **Deceptive Authentication**: Accepts any username and password, simulating a successful brute-force or unauthorized login.
- **Fake Interactive Shell**: Provides a basic deceptive shell (`root@ubuntu-server:~#`) that captures executed commands while throwing realistic "command not found" errors.
- **Threat Intelligence Logging**: Saves all connections, credentials, and commands in a structured JSON format (`honeytrap_logs.json`) for easy analysis.
- **Built-in Threat Reporting**: Includes a script to parse the logs and output top 10 lists of attackers' IPs, attempted usernames, passwords, and commands.

## Architecture
- **Core Library**: `paramiko` (for handling the SSH protocol).
- **Transport**: TCP Socket on port 2222.
- **Safety**: Safe to run; no OS interaction based on attacker input.

## Installation & Setup

1. **Clone/Navigate to the project directory:**
   ```bash
   cd honeytrap
   ```

2. **Create and activate a virtual environment (recommended):**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install the dependencies:**
   ```bash
   pip install paramiko
   ```

## Usage

### 1. Start the Honeypot
Run the main server script:
```bash
python main.py
```
*Note: The first time you run this, it will automatically generate a 2048-bit RSA key (`server.key`) to allow SSH clients to connect.*

The honeypot will start listening on `0.0.0.0:2222`.

### 2. Test the Honeypot Locally
You can test the honeypot by connecting to it via standard SSH:
```bash
ssh root@127.0.0.1 -p 2222
```
Enter *any* password when prompted, and you will be dropped into the fake shell. Try typing some commands (like `ls`, `whoami`, `uname -a`).

### 3. Analyze the Logs
All interactions are saved in `honeytrap_logs.json`. To generate a quick threat report, run the included parsing script:
```bash
python parse_logs.py
```
This will output the top 10 source IPs, usernames, passwords, and executed commands.

## ⚠️ Safety Warning
While HoneyTon does not execute commands, it is still a service listening on a port. If you plan to deploy this on the public internet (e.g., binding to port 22 in production), ensure it is running in an isolated environment (like a dedicated, isolated VM or Docker container) without access to sensitive internal networks.

## License
MIT License
