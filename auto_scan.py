import os
import sys
import argparse
import xml.etree.ElementTree as ET
from enum import StrEnum
import subprocess
import shlex
import logging

class Phases(StrEnum):
    INITIAL_SCAN = "Initial Scan"
    SERVICE_SCAN = "Service Scan"
    SERVICE_ENUMERATION = "Service Enumeration"


WINDOWS_PORTS = [135, 139, 445, 3389]
DOMAIN_CONTROLLER_PORTS = [88, 389, 636, 3268]
LINUX_PORTS = [22, 80, 443, 3306]

LDAP_PORTS = [389, 636, 3268, 3269]
REMOTE_ACCESS_PORTS = [22, 3389,5985, 5986]
KERBEROS_PORTS = [88, 464]
SMB_PORTS = [135,139, 445]
HTTP_PORTS = [80, 443,8080, 8443, 8000, 8081, 8888]

def parse_nmap_xml(file_path):

    root = ET.parse(file_path).getroot()

    for host in root.findall('host'):
        ip_address = host.find('address').get('addr')
        print(f"## Host: {ip_address}")

        host_obj = Host(ip_address)

        for port in host.findall('ports/port'):
            port_id = port.get('portid')
            protocol = port.get('protocol')
            state = port.find('state').get('state')
            service = port.find('service').get('name') if port.find('service') is not None else 'unknown'
            service_output = port.find('service').get('product') if port.find('service') is not None else 'unknown'
            all_scripts = port.findall('script')
            script_output = "\n".join([f"{script.get('id')}: {script.get('output')}" for script in all_scripts]) if all_scripts else 'No scripts run'

            version = port.find('service').get('version') if port.find('service') is not None else 'unknown'
            port_obj = Port(port_id, protocol, state, service, service_output, script_output)
            host_obj.add_port(port_obj)
    
    return host_obj

class Host:
    def __init__(self, ip_address):
        self.ip_address = ip_address
        self.ports = []

    def add_port(self, port):
        self.ports.append(port)

    def guess_os(self):
        if any(port.port_id in WINDOWS_PORTS for port in self.ports):
            return "Windows"
        elif any(port.port_id in DOMAIN_CONTROLLER_PORTS for port in self.ports):
            return "Domain Controller"
        elif any(port.port_id in LINUX_PORTS for port in self.ports):
            return "Linux"
        else:
            return "Unknown"

    def display_info(self):
        os_guess = self.guess_os()
        print(f"Operating System Guess: {os_guess}")
        ldap_ports = [port for port in self.ports if port.port_id in LDAP_PORTS]

        # Get it to group the ports by service type
        service_groups = {}

        for port in self.ports:
            # Group ports by service type
            if port.port_id in LDAP_PORTS:
                service_groups.setdefault("LDAP", []).append(port)
            elif port.port_id in REMOTE_ACCESS_PORTS:
                service_groups.setdefault("Remote Access", []).append(port)
            elif port.port_id in KERBEROS_PORTS:
                service_groups.setdefault("Kerberos", []).append(port)
            elif port.port_id in SMB_PORTS:
                service_groups.setdefault("SMB", []).append(port)
            elif port.port_id in HTTP_PORTS:
                service_groups.setdefault("HTTP", []).append(port)
            else:
                service_groups.setdefault("Other", []).append(port)

        # Display grouped ports in order, e.g. SMB, LDAP, HTTP, Kerberos, Remote Access, Other
        for service_type, ports in sorted(service_groups.items(), key=lambda x: ["SMB", "LDAP", "HTTP", "Kerberos", "Remote Access", "Other"].index(x[0])):
            if ports is None or len(ports) == 0:
                continue

            print(f"### {service_type} Ports:")            
            for port in ports:
                print(f"#### Port: {port.port_id}/{port.protocol} - {port.service} ({port.service_output})")

class Port:
    def __init__(self, port_id, protocol, state, service, service_output, script_output):
        self.port_id = int(port_id)
        self.protocol = protocol
        self.state = state
        self.service = service
        self.service_output = service_output
        self.script_output = script_output




class Scanner:
    def __init__(self, target_ip, test_mode=False):
        self.target_ip = target_ip
        self.test_mode = test_mode
        self.phase = Phases.INITIAL_SCAN
        self.initial_scan_path = f"scans/{self.target_ip}/{self.target_ip}_full_scan"
        self.service_scan_path = f"scans/{self.target_ip}/{self.target_ip}_service_scan"
        if not os.path.exists("scans"):
            os.mkdir("scans")
        if not os.path.exists(f"scans/{self.target_ip}"):
            os.mkdir(f"scans/{self.target_ip}")

    def run_initial_scan(self):

        logging.info(f"Running initial scan on {self.target_ip}...")
        
        initial_scan_command = f"sudo nmap -p- {self.target_ip} -sS -vv -oA scans/{self.target_ip}/{self.target_ip}_full_scan"
        logging.debug(f"Command Run: {initial_scan_command}")

        if self.test_mode:
            logging.info(f"Test mode enabled. Skipping actual scan execution.")
            return
        subprocess.run(shlex.split(initial_scan_command), check=True)

        logging.info(f"Initial scan completed. Results saved to {self.initial_scan_path}*.")

    def run_service_scan(self):
        service_scan_command = f"nmap -p $(cat scans/{self.target_ip}/{self.target_ip}_full_scan.nmap | grep \"/tcp\" |tr \"/\" \" \" |awk '{{print $1}}' ORS=',') {self.target_ip} -sV -sC -vv -oA scans/{self.target_ip}/{self.target_ip}_full_service_scan"
        
        logging.info(f"Running service scan on {self.target_ip}...")
        logging.debug(f"Command Run: {service_scan_command}")

        if self.test_mode:
            logging.info(f"Test mode enabled. Skipping actual scan execution.")
            return

        subprocess.run(shlex.split(service_scan_command), check=True)

        logging.info(f"Service scan completed. Results saved to {self.service_scan_path}*.")

    def parse_service_scan(self):
        service_scan_file = self.service_scan_path + ".xml"
        if not os.path.exists(service_scan_file):
            logging.error(f"Service scan file {service_scan_file} does not exist. Please run the service scan first.")
            return

        self.host = parse_nmap_xml(service_scan_file)

    def enumerate_services(self):
        if not hasattr(self, 'host'):
            logging.error("No host data available. Please parse the service scan first.")
            return

        ports = self.host.ports
        for port in ports:
            if port.port_id in LDAP_PORTS:
                logging.info(f"Enumerating LDAP service on port {port.port_id}...")
                # Add LDAP enumeration logic here
            elif port.port_id in REMOTE_ACCESS_PORTS:
                logging.info(f"Enumerating Remote Access service on port {port.port_id}...")
                # Add Remote Access enumeration logic here
            elif port.port_id in KERBEROS_PORTS:
                logging.info(f"Enumerating Kerberos service on port {port.port_id}...")
                # Add Kerberos enumeration logic here
            elif port.port_id in SMB_PORTS:
                logging.info(f"Enumerating SMB service on port {port.port_id}...")
                # Add SMB enumeration logic here
            elif port.port_id in HTTP_PORTS:
                logging.info(f"Enumerating HTTP service on port {port.port_id}...")
                # Add HTTP enumeration logic here
            else:
                logging.info(f"No specific enumeration logic for service on port {port.port_id}.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automated enumeration for OSCP")
    parser.add_argument("-t", "--target-ip", required=True, help="Target IP")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    parser.add_argument("--test", action="store_true", help="Run in test mode (no actual scans will be performed)")
    args = parser.parse_args()

    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)



    scanner = Scanner(args.target_ip, args.test)
    scanner.run_initial_scan()
    scanner.run_service_scan()
    scanner.parse_service_scan()
    scanner.enumerate_services()