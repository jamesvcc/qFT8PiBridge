# ADR-003: unauthenticated local management

Status: accepted by maintainer on 2026-11-29.

The appliance is intended for trusted home networks and a private portable hotspot. The maintainer explicitly chooses HTTP port 8080 with no login, token, TLS or management-action restriction. The existing bridge password does not protect the web portal.

Alternative considered: authenticated administration with protected transport or a physical-presence gate. Rejected to retain frictionless field operation.

Consequences: every reachable client can request privileged fixed actions. Network isolation is an operating assumption, not proof of identity. Do not expose this interface to an untrusted network or the Internet. A compromised trusted device can disrupt the appliance. This residual risk remains open for production assurance; it is not a resolved vulnerability. Revisit if the deployment model changes.
