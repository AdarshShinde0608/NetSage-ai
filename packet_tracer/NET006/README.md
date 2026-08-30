# Packet Tracer Lab Scenario: NET006 — Native VLAN Mismatch

## Topology
`SW1 (Port Gi0/1) <====== 802.1Q Trunk Link ======> SW2 (Port Gi0/1)`

## Intentionally Introduced Fault
SW1 configured with native VLAN 1, while SW2 configured with native VLAN 99.

## Diagnostic Evidence
```
SW1# show interfaces trunk
Port        Mode             Encapsulation  Status        Native vlan
Gi0/1       on               802.1q         trunking      1

SW2# show interfaces trunk
Port        Mode             Encapsulation  Status        Native vlan
Gi0/1       on               802.1q         trunking      99
```

## Human Correction Rationale
CDP alerts indicate native VLAN mismatch rather than missing trunk allowance.

## Corrective Cisco IOS Command
```cisco
SW1(config)# interface GigabitEthernet0/1
SW1(config-if)# switchport trunk native vlan 99
```
