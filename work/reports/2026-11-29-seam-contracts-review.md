Nitty Cycle 0.2 independent seam contracts review

The review walks Cycle 2 from startup through window close and records 11
ranked Display and PTY findings and four Cycle 4 findings. Six Cycle 2
findings are high severity. They cover event delivery and startup
negotiation, short-write progress, final output after shell exit, close
completion, interactive spawn and resize. The SSH and crypto findings
cover staged trust and authentication, borrowed transport crypto, remote
terminal outcomes and interoperable primitive capabilities. Each finding
quotes the contract and proposes wording for the required behavior.
Five replay scenarios carry the main races into Cycle 0.4.

Reviewed the contracts against the brief, plan, decisions and inventories.
Cross-checked the relevant Linux PTY, SDL, SSH and crypto interface claims
against public primary documentation. Verified quotations, local links,
finding counts, the required credit and the staged diff.

This was a source and contract review. Bridge event delivery, real display
input and drawing, PTY cleanup and exact Cycle 4 provider support remain
unverified at runtime.
