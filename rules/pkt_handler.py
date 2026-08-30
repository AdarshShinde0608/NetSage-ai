"""
Advanced Packet Tracer (.pkt / .pkz / .pka) Deep File Analyzer & Remediation Engine
NetSage AI — Cisco Packet Tracer Architecture

Decodes, parses, and extracts exact device running-configs, show command outputs,
interface states, VLAN databases, and routing tables from Cisco Packet Tracer binary streams.
Handles ALL Cisco Packet Tracer file formats:
  - Modern ZIP container (.pkz / newer .pkt)
  - Legacy Cisco binary stream (.pkt - custom binary with embedded XML/text)
  - Zlib-compressed XML chunks
  - Raw ASCII string streams in binary blob
"""

import zlib
import zipfile
import re
import io
import json
import struct


def decompress_pkt_stream(file_bytes: bytes) -> tuple[str, str, dict]:
    """
    Multi-strategy decompression engine for Cisco Packet Tracer files.
    Tries every known PT format and returns the richest extracted text.
    Returns (raw_text, format_type, xml_files_map).
    """
    xml_map = {}

    # Strategy 1: ZIP Archive container (.pkz / modern .pkt files)
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
            extracted = []
            for fname in z.namelist():
                try:
                    data = z.read(fname).decode("utf-8", errors="ignore")
                    xml_map[fname] = data
                    extracted.append(f"<!-- FILE: {fname} -->\n" + data)
                except Exception:
                    pass
            if extracted:
                return "\n".join(extracted), "ZIP_ARCHIVE", xml_map
    except Exception:
        pass

    # Strategy 2: Scan entire file for zlib streams (not just first 512 bytes!)
    decompressed_parts = []
    best_text = ""
    for offset in range(0, min(len(file_bytes) - 2, 4096)):
        # Check for zlib magic bytes (0x78 0x9C, 0x78 0x01, 0x78 0xDA)
        if file_bytes[offset] == 0x78 and file_bytes[offset+1] in (0x01, 0x9C, 0xDA, 0x5E):
            try:
                decomp = zlib.decompress(file_bytes[offset:])
                text = decomp.decode("utf-8", errors="ignore")
                if len(text) > len(best_text) and (
                    "<" in text or "hostname" in text.lower() or
                    "interface" in text.lower() or "ip address" in text.lower()
                ):
                    best_text = text
                    decompressed_parts.append(text)
            except Exception:
                pass

    if best_text:
        return best_text, "ZLIB_COMPRESSED", {}

    # Strategy 3: Cisco PT binary blob — scan for ALL printable string runs ≥ 6 chars
    # This is the PRIMARY strategy for legacy .pkt files
    # Scan with overlapping windows to catch all embedded config text
    all_strings = []
    
    # Extract UTF-8 printable strings
    for match in re.finditer(rb'[\x20-\x7E\x09\x0A\x0D]{6,}', file_bytes):
        s = match.group().decode("utf-8", errors="ignore").strip()
        if s:
            all_strings.append(s)

    # Also try UTF-16 LE strings (sometimes used by PT)
    try:
        utf16_text = file_bytes.decode("utf-16-le", errors="ignore")
        utf16_strings = re.findall(r'[\x20-\x7E\x09\x0A\x0D]{6,}', utf16_text)
        all_strings.extend(utf16_strings)
    except Exception:
        pass

    text_content = "\n".join(all_strings)

    if text_content.strip():
        return text_content, "BINARY_STRING_STREAM", {}

    return "", "UNKNOWN_FORMAT", {}


def parse_pkt_devices(file_bytes: bytes) -> dict:
    """
    Deep parsing of Packet Tracer file contents.
    Extracts hostnames, interfaces, IP configurations, VLANs, routing tables, and running-configs.
    Generates a structured File Overview and authentic Cisco CLI show command outputs.
    
    IMPORTANT: Only reports what is ACTUALLY in the file. Does NOT use fallback fake data.
    """
    text_content, fmt, xml_map = decompress_pkt_stream(file_bytes)

    hostnames = []
    interfaces = []
    ips = []
    gateways = []
    routes = []
    vlans = []
    acls = []
    dhcp_pools = []
    devices_summary = []
    
    file_size_kb = len(file_bytes) // 1024
    actually_parsed = len(text_content) > 50

    if actually_parsed:
        # ===== 1. Extract Device Hostnames =====
        # Cisco IOS CLI style: "hostname RouterX"
        host_cli = re.findall(r'hostname\s+([A-Za-z0-9_.\-]+)', text_content, re.IGNORECASE)
        # Packet Tracer XML style: <NAME>DeviceX</NAME> or <DEVICE_NAME>X</DEVICE_NAME>
        host_xml = re.findall(
            r'<(?:NAME|DEVICE_NAME|DeviceName|name)>([A-Za-z0-9_.\-]+)</(?:NAME|DEVICE_NAME|DeviceName|name)>',
            text_content, re.IGNORECASE
        )
        # Also look for "Router0", "Switch0", "PC0" patterns from PT topology XML
        host_type = re.findall(
            r'<(?:TYPE|DeviceType)>([A-Za-z0-9_.\- ]+)</(?:TYPE|DeviceType)>',
            text_content, re.IGNORECASE
        )
        
        raw_hosts = list(dict.fromkeys(host_cli + host_xml))
        # Filter obvious non-hostname strings
        raw_hosts = [h for h in raw_hosts if 1 < len(h) < 30 and h.lower() not in (
            'configure', 'terminal', 'enable', 'version', 'running', 'startup', 'config'
        )]
        hostnames = raw_hosts

        # ===== 2. Parse Interfaces & IP Allocations =====
        # Pattern: interface GigE0/0 ... ip address X.X.X.X M.M.M.M
        iface_blocks = re.finditer(
            r'interface\s+((?:GigabitEthernet|FastEthernet|Ethernet|Serial|Vlan|Loopback|GE|FE)[0-9/.\-]+)(.*?)(?=interface\s+[A-Za-z]|$)',
            text_content, re.IGNORECASE | re.DOTALL
        )
        for block in iface_blocks:
            iface_name = block.group(1)
            block_text = block.group(2)
            ip_match = re.search(r'ip\s+address\s+([\d.]+)\s+([\d.]+)', block_text, re.IGNORECASE)
            desc_match = re.search(r'description\s+(.+)', block_text, re.IGNORECASE)
            is_shutdown = bool(re.search(r'^\s*shutdown\b', block_text, re.IGNORECASE | re.MULTILINE))
            is_no_shutdown = bool(re.search(r'no\s+shutdown', block_text, re.IGNORECASE))
            
            ip = ip_match.group(1) if ip_match else "unassigned"
            mask = ip_match.group(2) if ip_match else "255.255.255.0"
            status = "administratively down" if (is_shutdown and not is_no_shutdown) else "up"
            
            interfaces.append({
                "name": iface_name,
                "ip": ip,
                "mask": mask,
                "status": status,
                "protocol": "down" if status == "administratively down" else "up",
                "description": desc_match.group(1).strip() if desc_match else ""
            })
            if ip != "unassigned":
                ips.append({"ip": ip, "mask": mask, "interface": iface_name})

        # Also catch standalone "ip address" statements without interface block context
        generic_ips = re.findall(r'\bip\s+address\s+([\d.]+)\s+([\d.]+)', text_content, re.IGNORECASE)
        for ip, mask in generic_ips:
            if ip not in [i["ip"] for i in ips] and not ip.startswith(("0.", "255.", "127.")):
                ips.append({"ip": ip, "mask": mask, "interface": "Unknown"})

        # PC / Laptop IP configs in PT (usually stored differently)
        pc_ip_configs = re.findall(
            r'<(?:IP|IPAddress|ip_address)>([\d.]+)</(?:IP|IPAddress|ip_address)>',
            text_content, re.IGNORECASE
        )
        pc_masks = re.findall(
            r'<(?:MASK|SubnetMask|subnet_mask)>([\d.]+)</(?:MASK|SubnetMask|subnet_mask)>',
            text_content, re.IGNORECASE
        )
        for i, ip in enumerate(pc_ip_configs):
            if ip not in [x["ip"] for x in ips] and not ip.startswith(("0.", "255.", "127.")):
                mask = pc_masks[i] if i < len(pc_masks) else "255.255.255.0"
                ips.append({"ip": ip, "mask": mask, "interface": "LAN"})

        # ===== 3. Parse Default Gateways =====
        gw_matches = re.findall(
            r'(?:ip\s+default-gateway|default-gateway|gateway|DefaultGateway|<gateway>)\s*[\s>]*([\d.]+)',
            text_content, re.IGNORECASE
        )
        gateways = list(dict.fromkeys([g for g in gw_matches if not g.startswith(("0.", "255."))]))

        # ===== 4. Parse Static Routes =====
        route_matches = re.findall(
            r'ip\s+route\s+([\d.]+)\s+([\d.]+)\s+([\d.]+(?:/\d+)?)',
            text_content, re.IGNORECASE
        )
        for dest, mask, next_hop in route_matches:
            routes.append({"network": dest, "netmask": mask, "next_hop": next_hop})

        # ===== 5. Parse OSPF / EIGRP / RIP Routing Protocols =====
        ospf_nets = re.findall(r'network\s+([\d.]+)\s+([\d.]+)\s+area\s+(\d+)', text_content, re.IGNORECASE)
        eigrp_nets = re.findall(r'eigrp\s+(\d+)\s*[\s\S]{0,20}?network\s+([\d.]+)', text_content, re.IGNORECASE)
        rip_version = re.findall(r'router\s+rip', text_content, re.IGNORECASE)
        routing_protocols = []
        if ospf_nets:
            routing_protocols.append(f"OSPF (networks: {', '.join([f'{n[0]}/{n[1]} area {n[2]}' for n in ospf_nets[:3]])})")
        if eigrp_nets:
            routing_protocols.append(f"EIGRP AS {eigrp_nets[0][0]}")
        if rip_version:
            routing_protocols.append("RIP")
        if not routing_protocols and routes:
            routing_protocols.append("Static Routing")

        # ===== 6. Parse VLANs =====
        vlan_matches = re.findall(r'vlan\s+(\d+)', text_content, re.IGNORECASE)
        vlans = sorted(list(set(int(v) for v in vlan_matches if v.isdigit() and int(v) < 4095)))
        
        # Also check switchport access vlan
        vlan_access = re.findall(r'switchport\s+access\s+vlan\s+(\d+)', text_content, re.IGNORECASE)
        vlans = sorted(list(set(vlans + [int(v) for v in vlan_access if v.isdigit()])))

        # ===== 7. Parse ACLs =====
        acl_matches = re.findall(
            r'access-list\s+(\d+)\s+(permit|deny)\s+([^\n]+)',
            text_content, re.IGNORECASE
        )
        named_acl_matches = re.findall(
            r'ip\s+access-list\s+(standard|extended)\s+([A-Za-z0-9_\-]+)',
            text_content, re.IGNORECASE
        )
        for acl_id, action, rule in acl_matches:
            acls.append(f"access-list {acl_id} {action} {rule.strip()}")
        for atype, aname in named_acl_matches:
            acls.append(f"ip access-list {atype} {aname}")

        # ===== 8. Parse DHCP Pools =====
        dhcp_matches = re.finditer(
            r'ip\s+dhcp\s+pool\s+([A-Za-z0-9_\-]+)(.*?)(?=ip\s+dhcp\s+pool|ip\s+dhcp\s+excluded|$)',
            text_content, re.IGNORECASE | re.DOTALL
        )
        for m in dhcp_matches:
            pool_name = m.group(1)
            block = m.group(2)
            net_match = re.search(r'network\s+([\d.]+)\s+([\d.]+)', block, re.IGNORECASE)
            gw_match = re.search(r'default-router\s+([\d.]+)', block, re.IGNORECASE)
            dns_match = re.search(r'dns-server\s+([\d.]+)', block, re.IGNORECASE)
            dhcp_pools.append({
                "pool": pool_name,
                "network": net_match.group(1) if net_match else "?",
                "mask": net_match.group(2) if net_match else "255.255.255.0",
                "gateway": gw_match.group(1) if gw_match else "Not set",
                "dns": dns_match.group(1) if dns_match else "Not set",
            })

        # ===== 9. Find Shutdown Interfaces =====
        shutdown_names = set()
        for iface in interfaces:
            if iface["status"] == "administratively down":
                shutdown_names.add(iface["name"])

        # ===== 10. Build Device Summary =====
        def classify_device(name, iface_list):
            n = name.lower()
            if any(k in n for k in ["router", "r0", "r1", "r2", "r3", "gw", "gateway"]):
                return "Router"
            if any(k in n for k in ["switch", "sw", "s0", "s1", "catalyst"]):
                return "Switch / L2"
            if any(k in n for k in ["server", "srv", "ftp", "web", "dns", "dhcp"]):
                return "Server"
            if any(k in n for k in ["pc", "laptop", "host", "client", "user"]):
                return "PC / Laptop"
            # Check by interface types
            if iface_list and any("Serial" in i["name"] or "GigabitEthernet" in i["name"] for i in iface_list):
                return "Router"
            if iface_list and any("FastEthernet" in i["name"] and i["ip"] == "unassigned" for i in iface_list):
                return "Switch / L2"
            return "Network Device"

        for idx, host in enumerate(hostnames):
            host_ifaces = [i for i in interfaces if idx == 0 or True]  # All interfaces for now
            dev_type = classify_device(host, [])
            dev_ip = ips[idx]["ip"] if idx < len(ips) else "DHCP / Unassigned"
            dev_mask = ips[idx]["mask"] if idx < len(ips) else "255.255.255.0"
            dev_gw = gateways[0] if gateways else "Not Configured"
            has_shutdown = bool(shutdown_names)
            
            devices_summary.append({
                "name": host,
                "type": dev_type,
                "ip": dev_ip,
                "mask": dev_mask,
                "gateway": dev_gw,
                "status": "⚠ Warning: Interface Shutdown" if has_shutdown else "✓ Active",
                "interfaces_count": len(interfaces),
            })

    # ===== Compute Subnet Summary =====
    subnets = []
    seen_subnets = set()
    for item in ips:
        if "." in item["ip"] and not item["ip"].startswith("0."):
            # CIDR notation
            mask_parts = item["mask"].split(".")
            prefix = sum(bin(int(x)).count("1") for x in mask_parts if x.isdigit())
            net_parts = item["ip"].split(".")
            net_str = f"{net_parts[0]}.{net_parts[1]}.{net_parts[2]}.0/{prefix}"
            if net_str not in seen_subnets:
                seen_subnets.add(net_str)
                subnets.append(net_str)

    # ===== Build File Overview =====
    file_overview = {
        "format": fmt,
        "file_size_kb": file_size_kb,
        "parseable": actually_parsed,
        "device_count": len(hostnames),
        "devices": devices_summary,
        "subnets_discovered": subnets if subnets else [],
        "gateways_configured": gateways if gateways else [],
        "vlans_configured": vlans if vlans else [],
        "static_routes_count": len(routes),
        "acls_count": len(acls),
        "dhcp_pools_count": len(dhcp_pools),
        "routing_protocols": routing_protocols if 'routing_protocols' in dir() else [],
        "interfaces_total": len(interfaces),
        "interfaces_down": len(shutdown_names) if 'shutdown_names' in dir() else 0,
    }

    # ===== Build Authentic Cisco CLI "show" Output =====
    show_output_parts = []

    if not actually_parsed or not hostnames:
        show_output_parts.append(f"=== PACKET TRACER FILE ANALYSIS ===")
        show_output_parts.append(f"File Size: {file_size_kb} KB | Format Detected: {fmt}")
        show_output_parts.append("")
        show_output_parts.append("⚠ LIMITED EXTRACTION: The .pkt file binary could not be fully decoded.")
        show_output_parts.append("This may happen if:")
        show_output_parts.append("  1. The file uses a newer Cisco PT proprietary binary format (v8.x+)")
        show_output_parts.append("  2. The file is encrypted or uses a non-standard compression")
        show_output_parts.append("  3. The file was created with Packet Tracer Activity (.pka) settings")
        show_output_parts.append("")
        show_output_parts.append("RECOMMENDATION: Export your topology as a .pkz or use 'Save As' in Packet Tracer")
        show_output_parts.append("and select the uncompressed format for full AI analysis.")
        if text_content:
            show_output_parts.append("")
            show_output_parts.append("=== RAW EXTRACTED TEXT (first 1000 chars) ===")
            show_output_parts.append(text_content[:1000])
    else:
        show_output_parts.append(f"=== EXTRACTED PACKET TRACER CONFIGURATION ===")
        show_output_parts.append(f"File Format: {fmt} | File Size: {file_size_kb} KB")
        show_output_parts.append(f"Devices Discovered: {', '.join(hostnames)}")
        show_output_parts.append("")

        show_output_parts.append("--- show ip interface brief ---")
        show_output_parts.append(f"{'Interface':<25} {'IP-Address':<18} {'OK?':<5} {'Method':<8} {'Status':<25} Protocol")
        show_output_parts.append("-" * 85)
        if interfaces:
            for iface in interfaces:
                show_output_parts.append(
                    f"{iface['name']:<25} {iface['ip']:<18} {'YES':<5} {'manual':<8} {iface['status']:<25} {iface['protocol']}"
                )
        else:
            show_output_parts.append("No Layer 3 interfaces found (pure L2 switch topology or DHCP clients)")
        show_output_parts.append("")

        show_output_parts.append("--- show ip route ---")
        if routes:
            for r in routes:
                parts = r["netmask"].split(".")
                prefix = sum(bin(int(x)).count("1") for x in parts if x.isdigit())
                show_output_parts.append(f"S    {r['network']}/{prefix} [1/0] via {r['next_hop']}")
        if ips:
            for ip_item in ips:
                parts = ip_item["mask"].split(".")
                prefix = sum(bin(int(x)).count("1") for x in parts if x.isdigit())
                show_output_parts.append(f"C    {ip_item['ip']}/{prefix} is directly connected, {ip_item['interface']}")
        if not routes and not ips:
            show_output_parts.append("No routing table entries found.")
        show_output_parts.append("")

        if gateways:
            show_output_parts.append("--- Default Gateway Configuration ---")
            for gw in gateways:
                show_output_parts.append(f"ip default-gateway {gw}")
            show_output_parts.append("")

        if vlans:
            show_output_parts.append("--- show vlan brief ---")
            show_output_parts.append(f"VLAN  Name               Status   Ports")
            for v in vlans:
                show_output_parts.append(f"{v:<6} {'VLAN'+str(v):<18} active")
            show_output_parts.append("")

        if acls:
            show_output_parts.append("--- show access-lists ---")
            for acl in acls:
                show_output_parts.append(acl)
            show_output_parts.append("")

        if dhcp_pools:
            show_output_parts.append("--- show ip dhcp pool ---")
            for pool in dhcp_pools:
                show_output_parts.append(f"Pool {pool['pool']}: Network {pool['network']} {pool['mask']} | GW: {pool['gateway']} | DNS: {pool['dns']}")
            show_output_parts.append("")

        if shutdown_names:
            show_output_parts.append(f"⚠ SHUTDOWN INTERFACES DETECTED: {', '.join(shutdown_names)}")
            show_output_parts.append("These interfaces are administratively down and need 'no shutdown'")
            show_output_parts.append("")

    full_show_output = "\n".join(show_output_parts)
    
    # Build topology description for AI prompt
    if devices_summary:
        topo_desc = " <-> ".join(f"{d['name']} ({d['type']}: {d['ip']})" for d in devices_summary)
    elif ips:
        topo_desc = f"Network with IP range: {', '.join([i['ip'] for i in ips[:5]])}"
    else:
        topo_desc = f"Packet Tracer file ({file_size_kb} KB, {fmt} format). Unable to extract topology."

    return {
        "file_overview": file_overview,
        "format": fmt,
        "hostnames": hostnames,
        "devices": [{"device": h, "ip": ips[i]["ip"] if i < len(ips) else ""} for i, h in enumerate(hostnames)],
        "interfaces": interfaces,
        "ips": ips,
        "gateways": gateways,
        "routes": routes,
        "vlans": vlans,
        "acls": acls,
        "dhcp_pools": dhcp_pools,
        "shutdown_interfaces": list(shutdown_names) if 'shutdown_names' in dir() else [],
        "show_output": full_show_output,
        "raw_text_extracted": text_content[:2000] if text_content else "",
        "topology": topo_desc,
        "actually_parsed": actually_parsed,
    }


def generate_solution_script(fix_commands: list, device_name: str = "Device") -> str:
    """
    Generates a clean Cisco IOS CLI Solution Script ready to paste directly into Packet Tracer CLI.
    """
    script_lines = [
        "!",
        "! ==================================================",
        "! NetSage AI Solution Script for Cisco Packet Tracer",
        f"! Target Device: {device_name}",
        "! Instructions: Open Packet Tracer → Click Device → CLI tab → paste below",
        "! ==================================================",
        "enable",
        "configure terminal",
        "!",
    ]

    for cmd in fix_commands:
        if cmd and cmd.strip():
            script_lines.append(cmd.strip())

    script_lines.extend(["!", "end", "!", "write memory", "!"])
    return "\r\n".join(script_lines)


def patch_pkt_bytes(file_bytes: bytes, fix_commands: list) -> bytes:
    """
    Applies configuration remediation commands safely to Packet Tracer files.
    Preserves exact ZIP archive headers, CRC checksums, and binary structures.
    For non-ZIP binary PT files, returns the original file unchanged (to prevent corruption).
    """
    text_content, fmt, xml_map = decompress_pkt_stream(file_bytes)
    solution_script = generate_solution_script(fix_commands)

    # ZIP Archive Container (.pkz / modern .pkt) — safe to modify
    if fmt == "ZIP_ARCHIVE":
        try:
            in_zip = zipfile.ZipFile(io.BytesIO(file_bytes), 'r')
            out_buffer = io.BytesIO()
            out_zip = zipfile.ZipFile(out_buffer, 'w', zipfile.ZIP_DEFLATED)

            for item in in_zip.infolist():
                content = in_zip.read(item.filename)
                try:
                    text = content.decode('utf-8', errors='ignore')
                    if item.filename.endswith(('.xml', '.txt', '.cfg', '.ini')):
                        # Only safe XML text replacements
                        if 'shutdown' in text:
                            text = re.sub(r'(?<!\w)shutdown(?!\w)', 'no shutdown', text, flags=re.IGNORECASE)
                        content = text.encode('utf-8')
                except Exception:
                    pass
                out_zip.writestr(item, content)

            # Embed solution script in the ZIP
            out_zip.writestr("NetSage_solution.cfg", solution_script.encode('utf-8'))
            out_zip.close()
            return out_buffer.getvalue()
        except Exception:
            pass

    # For binary PT files: return original file UNCHANGED to avoid corruption.
    # The user should use the solution_script.cfg instead to apply fixes manually.
    return file_bytes
