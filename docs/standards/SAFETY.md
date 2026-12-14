# Operational safety · §§4–6 and 9

Classify whether a change can interrupt audio, CAT, timing, power, USB or network access. Use isolated fixtures only in CI. Before disruptive physical work disable TX, apply the required physical inhibition, disconnect operating clients, confirm idle at the station and maintain independent access. Stop when evidence conflicts. Check the station again after recovery before reconnecting.

Test rejection on missing or busy transport, stale requests and changed update offers. Record the remaining interval between validation and state change. A TCP observation cannot prove RF inhibition. Review GPIO, UPS calibration, advisory limits and wiring with the actual board documentation. Never add automatic power actions through a presentation change. Record any safety failure as blocking with reproduction and retest evidence.
