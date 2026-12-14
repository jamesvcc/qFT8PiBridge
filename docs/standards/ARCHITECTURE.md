# Architecture · §§3–4 and 9

Read the [decision record](../architecture/DECISIONS.md), [bridge contract](../architecture/BRIDGE.md) and [settings contract](../architecture/SETTINGS.md). Trace changes from producer through validation and expiry to every consumer. Document process identity, network scope, units, missing values, fallback and restart sequence. Exercise malformed, delayed and unavailable sources.

The operating client owns decoding and transmission decisions. Only the bridge handles the radio. Local reporting is optional. Independent services consume snapshots and must fail without stopping the bridge. A display driver or UPS backend belongs behind its existing interface. Review unit dependencies, rollback across service migrations and preservation of SSH and existing profiles. Include a diagram diff or a reason that topology stays intact.
