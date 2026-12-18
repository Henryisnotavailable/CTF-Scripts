import xml.etree.ElementTree as ET

import argparse

WINDOWS_PORTS = [135, 139, 445, 3389]
DOMAIN_CONTROLLER_PORTS = [88, 389, 636, 3268]
LINUX_PORTS = [22, 80, 443, 3306]

LDAP_PORTS = [389, 636, 3268, 3269]
REMOTE_ACCESS_PORTS = [22, 3389,5985, 5986]
KERBEROS_PORTS = [88, 464]
SMB_PORTS = [135,139, 445]
HTTP_PORTS = [80, 443,8080, 8443, 8000, 8081, 8888]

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse Nmap XML output and display host information.")
    parser.add_argument("-f","--file", help="Path to the Nmap XML file.", required=True)
    args = parser.parse_args()
    host = parse_nmap_xml(args.file)
    host.display_info()
