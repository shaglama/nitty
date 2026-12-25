Inventory the Linux libraries behind Nitty’s driver seams

Added the Cycle 0.1 inventory in `nitty/research/04-ecosystem-inventory.md`. It maps six research areas to the PTY/process, display, SSH and crypto seams and to the parser and grid that Nitty owns. It covers each candidate's public interface, compatibility evidence, maintenance, licence and Linux development package.

Checked the package names and versions against Debian 13 listings, with Alpine edge as the verified wolfSSH packaging example. Cross-checked the glibc libutil transition, Qt Widgets language and licensing, SDL branch status, text-stack responsibilities, crypto compatibility policies and terminal helper APIs against public sources. Verified the relative document links and the staged diff.

Research only. The inventory does not establish runtime behavior, Bridge integration or performance. Debian 13 packaging for wolfSSH and compatibility guarantees for several smaller libraries remain unconfirmed.
