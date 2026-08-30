# Packet Tracer Lab Scenario: NET014 — Interface on Wrong Subnet

## Topology
`R1 (Gig0/1: 192.168.30.2/24) <==== Point-to-Point Link ====> R2 (Gig0/1: 192.168.20.1/24)`

## Intentionally Introduced Fault
Interface Gig0/1 on R1 was accidentally assigned IP `192.168.30.2/24` instead of `192.168.20.2/24`.

## Diagnostic Evidence
```
R1# show ip interface brief
Interface                  IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0         192.168.10.1    YES manual up                    up
GigabitEthernet0/1         192.168.30.2    YES manual up                    up

R1# ping 192.168.20.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 192.168.20.1, timeout is 2 seconds:
.....
Success rate is 0 percent (0/5)
```

## Corrective Cisco IOS Command
```cisco
R1(config)# interface GigabitEthernet0/1
R1(config-if)# ip address 192.168.20.2 255.255.255.0
```
