# Packet Tracer Lab Scenario: NET010 — Missing Static Route

## Topology
`PC1 (192.168.10.20/24) -> SW1 -> R1 (10.0.0.1/30) <====> R2 (10.0.0.2/30) -> Server1 (192.168.30.10/24)`

## Intentionally Introduced Fault
The static route to `192.168.30.0/24` was deleted on Router `R1`.

## Diagnostic CLI Evidence
```
R1# show ip route
Codes: C - connected, S - static, R - RIP, M - mobile, B - BGP
       D - EIGRP, EX - EIGRP external, O - OSPF

Gateway of last resort is not set

C    192.168.10.0/24 is directly connected, GigabitEthernet0/0
C    10.0.0.0/30 is directly connected, GigabitEthernet0/1
```

## Corrective Cisco IOS Command
```cisco
R1(config)# ip route 192.168.30.0 255.255.255.0 10.0.0.2
```

## Post-Fix Verification
```cisco
R1# ping 192.168.30.10
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 192.168.30.10, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 1/2/4 ms
```
