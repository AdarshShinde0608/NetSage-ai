"""
Evidence Parser Service — NetSage AI
Normalizes raw CLI output into structured records according to Section 7 & 8.
"""
import re
import ipaddress
from typing import Dict, Any, List, Optional


class EvidenceParser:

    @staticmethod
    def identify_command_type(text: str) -> str:
        """Infer Cisco show or test command type from raw CLI text."""
        lowered = text.lower().strip()
        if "show ip interface brief" in lowered or ("interface" in lowered and "ip-address" in lowered and "ok?" in lowered):
            return "show ip interface brief"
        if "show ip route" in lowered or ("codes:" in lowered and "gateway of last resort" in lowered) or "c - connected" in lowered:
            return "show ip route"
        if "show vlan brief" in lowered or "show vlan" in lowered or ("vlan" in lowered and "name" in lowered and "status" in lowered and "ports" in lowered):
            return "show vlan brief"
        if "show access-lists" in lowered or "show ip access-list" in lowered or "standard ip access list" in lowered or "extended ip access list" in lowered:
            return "show access-lists"
        if "show ip dhcp binding" in lowered or "show ip dhcp pool" in lowered or "ip dhcp excluded-address" in lowered:
            return "show ip dhcp"
        if "show interfaces trunk" in lowered or "mode encapsulation status" in lowered:
            return "show interfaces trunk"
        if "show running-config" in lowered or "building configuration" in lowered or "version " in lowered:
            return "show running-config"
        if "ping" in lowered or "sending 5" in lowered or "success rate is" in lowered or "bytes from" in lowered:
            return "ping"
        if "ipconfig" in lowered or "ipv4 address" in lowered or "default gateway" in lowered:
            return "ipconfig"
        return "raw_cli"

    @classmethod
    def parse(cls, raw_output: str, command_hint: Optional[str] = None) -> Dict[str, Any]:
        """Parse raw text into structured JSON."""
        cmd_type = command_hint or cls.identify_command_type(raw_output)
        res: Dict[str, Any] = {
            "command_type": cmd_type,
            "raw_length": len(raw_output),
            "parsed": {}
        }

        if cmd_type == "show ip interface brief":
            res["parsed"]["interfaces"] = cls.parse_ip_int_brief(raw_output)
        elif cmd_type == "show ip route":
            res["parsed"]["routes"] = cls.parse_ip_route(raw_output)
        elif cmd_type == "show vlan brief":
            res["parsed"]["vlans"] = cls.parse_vlan_brief(raw_output)
        elif cmd_type == "show access-lists":
            res["parsed"]["acls"] = cls.parse_acls(raw_output)
        elif cmd_type == "ping":
            res["parsed"]["ping"] = cls.parse_ping(raw_output)
        elif cmd_type == "ipconfig":
            res["parsed"]["host_ip"] = cls.parse_ipconfig(raw_output)
        else:
            res["parsed"]["generic_lines"] = [line.strip() for line in raw_output.splitlines() if line.strip()]

        return res

    @staticmethod
    def parse_ip_int_brief(text: str) -> List[Dict[str, str]]:
        interfaces = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.lower().startswith("interface"):
                continue
            parts = re.split(r'\s{2,}|\t+', line)
            if len(parts) >= 5:
                interfaces.append({
                    "interface": parts[0].strip(),
                    "ip": parts[1].strip(),
                    "status": parts[4].strip() if len(parts) > 4 else "unknown",
                    "protocol": parts[5].strip() if len(parts) > 5 else "unknown"
                })
            else:
                # regex fallback
                m = re.match(r'^([\w\d\/\.\-]+)\s+([\d\.]+|unassigned)\s+\w+\s+\w+\s+(administratively down|up|down)\s+(up|down)', line, re.IGNORECASE)
                if m:
                    interfaces.append({
                        "interface": m.group(1),
                        "ip": m.group(2),
                        "status": m.group(3),
                        "protocol": m.group(4)
                    })
        return interfaces

    @staticmethod
    def parse_ip_route(text: str) -> List[Dict[str, Any]]:
        routes = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("Gateway") or line.startswith("Codes:"):
                continue
            # Match static/connected/OSPF/EIGRP routes e.g. S 192.168.30.0/24 [1/0] via 10.0.0.2
            m = re.match(r'^([SCDROIE*]+)\s+([\d\.\/]+)(?:\s+\[\d+\/\d+\])?(?:\s+via\s+([\d\.]+))?(?:,\s+([\w\d\/\.\-]+))?', line)
            if m:
                routes.append({
                    "type": m.group(1).strip(),
                    "network": m.group(2).strip(),
                    "next_hop": m.group(3) or "direct",
                    "interface": m.group(4) or ""
                })
            elif re.search(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?:/\d{1,2})?\b', line):
                routes.append({"raw_route_entry": line})
        return routes

    @staticmethod
    def parse_vlan_brief(text: str) -> List[Dict[str, Any]]:
        vlans = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.lower().startswith("vlan") or line.startswith("----"):
                continue
            m = re.match(r'^(\d+)\s+([\w\-_]+)\s+(\w+)\s*(.*)', line)
            if m:
                vlans.append({
                    "vlan_id": int(m.group(1)),
                    "name": m.group(2),
                    "status": m.group(3),
                    "ports": [p.strip() for p in m.group(4).split(",") if p.strip()]
                })
        return vlans

    @staticmethod
    def parse_acls(text: str) -> List[Dict[str, Any]]:
        acls = []
        current_acl = None
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            header_m = re.match(r'^(?:Standard|Extended)\s+IP\s+access\s+list\s+([\w\-]+)', line, re.IGNORECASE)
            if header_m:
                current_acl = {"name": header_m.group(1), "rules": []}
                acls.append(current_acl)
            elif current_acl is not None:
                current_acl["rules"].append(line)
        return acls

    @staticmethod
    def parse_ping(text: str) -> Dict[str, Any]:
        match = re.search(r'Success rate is (\d+) percent \((\d+)/(\d+)\)', text, re.IGNORECASE)
        if match:
            percent = int(match.group(1))
            return {
                "success_rate": percent,
                "sent": int(match.group(3)),
                "received": int(match.group(2)),
                "is_success": percent >= 80
            }
        
        # PC ping format (e.g. Received = 4, Lost = 0)
        pc_m = re.search(r'Packets: Sent = (\d+), Received = (\d+), Lost = (\d+)', text, re.IGNORECASE)
        if pc_m:
            received = int(pc_m.group(2))
            sent = int(pc_m.group(1))
            rate = (received / sent) * 100 if sent > 0 else 0
            return {
                "success_rate": rate,
                "sent": sent,
                "received": received,
                "is_success": rate >= 75
            }

        if "!!!!!" in text or "Reply from" in text:
            return {"is_success": True, "success_rate": 100}
        if "....." in text or "timed out" in text or "Destination host unreachable" in text:
            return {"is_success": False, "success_rate": 0}

        return {"is_success": False, "raw": text}

    @staticmethod
    def parse_ipconfig(text: str) -> Dict[str, str]:
        info = {}
        ip_m = re.search(r'IPv4 Address[.\s]*:\s*([\d\.]+)', text, re.IGNORECASE) or re.search(r'IP Address[.\s]*:\s*([\d\.]+)', text, re.IGNORECASE)
        mask_m = re.search(r'Subnet Mask[.\s]*:\s*([\d\.]+)', text, re.IGNORECASE)
        gw_m = re.search(r'Default Gateway[.\s]*:\s*([\d\.]+)', text, re.IGNORECASE)
        if ip_m:
            info["ip"] = ip_m.group(1)
        if mask_m:
            info["mask"] = mask_m.group(1)
        if gw_m:
            info["gateway"] = gw_m.group(1)
        return info
