import socket
import paramiko
import threading
import json
import os
from datetime import datetime

# Logging setup
LOG_FILE = "honeytrap_logs.json"

def log_event(event_type, ip, data):
    event = {
        "timestamp": datetime.utcnow().isoformat(),
        "event_type": event_type,
        "ip": ip,
        **data
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(event) + "\n")
    print(f"[*] Logged: {event}")

# RSA Key Generation / Loading
HOST_KEY_FILE = "server.key"

def get_host_key():
    if not os.path.exists(HOST_KEY_FILE):
        print(f"[*] Generating new RSA key at {HOST_KEY_FILE}...")
        key = paramiko.RSAKey.generate(2048)
        key.write_private_key_file(HOST_KEY_FILE)
        print("[*] Key generation complete.")
    return paramiko.RSAKey(filename=HOST_KEY_FILE)

class FakeSSHServer(paramiko.ServerInterface):
    def __init__(self, client_ip):
        self.client_ip = client_ip
        self.event = threading.Event()

    def check_channel_request(self, kind, chanid):
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_auth_password(self, username, password):
        log_event("authentication_attempt", self.client_ip, {
            "username": username,
            "password": password
        })
        # Always return successful to trick the attacker
        return paramiko.AUTH_SUCCESSFUL

    def get_allowed_auths(self, username):
        return "password"

    def check_channel_pty_request(self, channel, term, width, height, pixelwidth, pixelheight, modes):
        return True
        
    def check_channel_shell_request(self, channel):
        self.event.set()
        return True

def handle_connection(client_socket, client_ip, host_key):
    print(f"[*] Handling connection from {client_ip}")
    transport = paramiko.Transport(client_socket)
    
    try:
        transport.add_server_key(host_key)
        transport.local_version = "SSH-2.0-OpenSSH_8.2p1 Ubuntu-4ubuntu0.1"
        server = FakeSSHServer(client_ip)
        
        try:
            transport.start_server(server=server)
        except paramiko.SSHException as e:
            print(f"[-] SSH negotiation failed: {e}")
            return
            
        channel = transport.accept(20)
        if channel is None:
            print("[-] No channel.")
            return
            
        print("[*] Authenticated successfully, giving fake shell.")
        server.event.wait(10)
        
        if not server.event.is_set():
            print("[-] Client never asked for a shell.")
            channel.close()
            return
            
        # Send fake prompt
        channel.send(b"root@ubuntu-server:~# ")
        
        while True:
            try:
                command = b""
                while True:
                    char = channel.recv(1)
                    if not char:
                        break
                    
                    channel.send(char) # echo back
                    
                    if char == b'\r':
                        channel.send(b'\n')
                        break
                    if char == b'\x03': # Ctrl+C
                        command = b"^C"
                        channel.send(b'\n')
                        break
                    if char == b'\x08' or char == b'\x7f': # Backspace
                        # Simple backspace handling for display
                        if len(command) > 0:
                            command = command[:-1]
                            channel.send(b'\b \b')
                        continue
                    
                    command += char
                
                if not command:
                    break
                    
                cmd_str = command.decode('utf-8', errors='ignore').strip()
                
                if cmd_str in ["exit", "logout"]:
                    channel.send(b"logout\r\n")
                    break
                elif cmd_str and cmd_str != "^C":
                    log_event("command_execution", client_ip, {
                        "command": cmd_str
                    })
                    channel.send(f"bash: {cmd_str}: command not found\r\n".encode('utf-8'))
                
                channel.send(b"root@ubuntu-server:~# ")
                
            except socket.timeout:
                pass
            except Exception as e:
                print(f"[-] Error handling shell: {e}")
                break
                
    except Exception as e:
        print(f"[-] Error: {e}")
    finally:
        try:
            transport.close()
        except:
            pass
        print(f"[*] Connection from {client_ip} closed.")

def main():
    host_key = get_host_key()
    
    listen_port = 2222
    listen_addr = "0.0.0.0"
    
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind((listen_addr, listen_port))
        server_socket.listen(100)
        print(f"[+] HoneyTrap SSH server listening on {listen_addr}:{listen_port}...")
        
        while True:
            client_socket, client_addr = server_socket.accept()
            client_ip = client_addr[0]
            
            log_event("connection_established", client_ip, {})
            
            client_thread = threading.Thread(
                target=handle_connection,
                args=(client_socket, client_ip, host_key)
            )
            client_thread.daemon = True
            client_thread.start()
            
    except KeyboardInterrupt:
        print("\n[-] Shutting down HoneyTrap...")
    except Exception as e:
        print(f"[-] Server error: {e}")
    finally:
        server_socket.close()

if __name__ == "__main__":
    main()
