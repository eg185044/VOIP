# VoIP Glossary

1. **VoIP — Voice over Internet Protocol** — Enables voice and video calls over an IP network instead of traditional telephone lines.
2. **Phone / Endpoint** — A desk phone, softphone, mobile app, or browser used to make and receive VoIP calls.
3. **PBX — Private Branch Exchange** — Manages extensions, users, internal calls, call routing, voicemail, queues, and external connections.
4. **UC — Unified Communications** — Combines voice, video, messaging, meetings, presence, and collaboration in one platform.
5. **Basic Call Flow** — Phone → PBX/UC → SBC → SIP Trunk Provider → PSTN or another VoIP network.
6. **SBC — Session Border Controller** — Protects, controls, translates, and routes VoIP traffic between internal and external networks.
7. **SIP Trunk Provider** — Connects the organization's VoIP platform to external mobile, landline, and international telephone networks.
8. **PSTN — Public Switched Telephone Network** — The global public telephone network used to reach traditional phone numbers.
9. **SIP — Session Initiation Protocol** — Starts, controls, modifies, and ends calls using messages such as REGISTER, INVITE, ACK, and BYE.
10. **SIP REGISTER** — Registers a phone or user account with the PBX so the system knows where to deliver incoming calls.
11. **SIP INVITE** — Requests the creation of a new voice or video session between two endpoints.
12. **SIP ACK / BYE** — ACK confirms that a call was answered, while BYE terminates an active call.
13. **SDP — Session Description Protocol** — Describes the media type, codec, IP address, protocol, and RTP ports used during the call.
14. **Codec** — Converts and compresses voice into network packets; common examples include G.711, G.729, and Opus.
15. **RTP — Real-time Transport Protocol** — Carries the actual live voice or video stream between call participants.
16. **RTCP — Real-time Transport Control Protocol** — Reports media-quality information such as jitter, delay, packet loss, and packet statistics.
17. **SRTP — Secure Real-time Transport Protocol** — Encrypts and authenticates RTP media to protect voice and video traffic.
18. **TLS — Transport Layer Security** — Encrypts SIP signaling, commonly over TCP port 5061, to protect call-control information.
19. **UDP — User Datagram Protocol** — Provides fast, low-overhead transport and is commonly used for RTP media traffic.
20. **TCP — Transmission Control Protocol** — Provides reliable delivery and is commonly used for SIP signaling and SIP over TLS.
21. **DNS — Domain Name System** — Resolves SIP domains, PBX names, SBC addresses, and service records into IP addresses.
22. **NTP — Network Time Protocol** — Synchronizes system clocks for accurate logs, certificates, call records, monitoring, and troubleshooting.
23. **NAT — Network Address Translation** — Converts private IP addresses to public addresses and must be handled correctly to prevent one-way audio.
24. **Firewall** — Allows only approved SIP, TLS, RTP, management, and monitoring traffic between VoIP systems and networks.
25. **VoIP Quality** — Low latency, low jitter, and minimal packet loss are required for clear and stable voice communication.
26. **Common VoIP Problems** — High delay, jitter, packet loss, NAT errors, or blocked RTP ports can cause robotic audio, silence, or dropped calls.
27. **OpenShift / Kubernetes** — Runs VoIP services such as SIP proxies, SBCs, media services, monitoring, and databases as containers.
28. **Helm Chart** — A reusable Kubernetes package that deploys VoIP applications, services, configuration, secrets, storage, and dependencies.
29. **PostgreSQL** — Stores VoIP users, configuration, routing rules, call records, application state, and reporting information.
30. **OVN-Kubernetes, Multus, SR-IOV, and Operators** — OVN provides pod networking, Multus adds multiple interfaces, SR-IOV delivers low-latency NIC access, and Operators automate deployment and recovery.
