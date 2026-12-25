# Research 01 — Tabby feature inventory

By Sol (OpenAI), task by Muse Wonder (Meta).

Checked 2026-11-28. The inventory uses Tabby's [website][site], [tagged README][readme], [wiki][wiki], [maintainer tips][tips], [release notes][r238], [plugin API docs][api], and the v1.0.238 settings labels and defaults where prose docs leave gaps. The website's page metadata identifies the local, SSH, and Telnet roles. The tagged sources supply most details below.

**Core** marks behavior that defines Tabby's terminal or connection-manager experience. **Edge** marks a narrower workflow, platform integration, or refinement that can come later. These are research judgments about product parity. Nitty's [plan](../PLAN.md) still puts local shells first and the network and serial connectors later. The inventory covers desktop behavior with selected Web and plugin features for context. It is based on documentation and public settings evidence. Exact VT coverage, Unicode edge cases, and platform-specific behavior require runtime validation.

## Terminal behavior

| Feature | Mark | Observable behavior and source |
| --- | --- | --- |
| VT emulation | **Core** | Runs text and full-screen terminal applications. Tabby advertises VT220 plus extensions without enumerating a complete compatibility matrix. [Terminal README][readme-terminal] |
| Unicode and wide glyphs | **Core** | Displays Unicode, including double-width characters. The tagged frontend selects xterm.js's Unicode 11 width provider. Emoji clusters and ambiguous-width behavior remain unverified. [README][readme], [Unicode setting][frontend-unicode] |
| Terminal mouse reporting | **Core** | Supports application mouse tracking, including button and motion modes and SGR mouse reporting. [Frontend mouse modes][frontend-mouse], [v1.0.237 release][r237] |
| Scrollback | **Core** | Keeps a configurable number of prior output lines. The tagged default is 25,000. [Terminal settings][terminal-render], [Tagged defaults][terminal-defaults] |
| Selection, copy, and paste | **Core** | Selects and copies terminal text, pastes clipboard contents, and lets users configure word boundaries for double-click selection. [Clipboard and mouse settings][terminal-clipboard], [Platform shortcuts][terminal-defaults] |
| Scrollback search | **Core** | Finds matches up or down with case, regular-expression, and whole-word options. [Search panel][search], [v1.0.236 release][r236] |
| Bracketed paste | **Core** | Wraps pasted input when the application enables bracketed-paste mode. [Clipboard settings][terminal-clipboard] |
| Paste safeguards | **Edge** | Can confirm multiline paste or turn pasted line breaks into spaces. [Clipboard settings][terminal-clipboard] |
| Mouse and rich clipboard options | **Edge** | Can copy on selection, copy with formatting, paste on middle click, or change right-click behavior. [Clipboard and mouse settings][terminal-clipboard] |
| Scroll on input | **Edge** | Can return the view to the live bottom when the user types. [Terminal settings][terminal-input] |
| Application-set titles | **Edge** | Accepts title updates from terminal applications. Profiles can keep a fixed connection name. [Frontend title handler][frontend-title], [Profile editor][profile-edit] |
| Clickable output | **Edge** | The bundled linkifier handles URLs, IPs, and file paths. A modifier can be required for clicks. [Linkifier README][linkifier], [Mouse settings][terminal-clipboard] |
| Keyboard compatibility | **Edge** | Can treat Alt or Option as Meta and select a Backspace mode where the profile exposes it. [Terminal settings][terminal-input], [Input settings][backspace] |
| Font ligatures | **Edge** | Optionally joins supported character sequences typographically while displaying terminal text. [Terminal README][readme-terminal], [Appearance settings][appearance] |
| Renderer selection | **Edge** | Offers WebGL and an option labelled Canvas on desktop. The release notes also document DOM fallback during GPU resets. Renderer selection is labelled experimental. [Rendering settings][terminal-render], [v1.0.235 release][r235] |
| Sixel graphics | **Edge** | Can display images encoded as Sixel. The settings label it experimental. [Rendering settings][terminal-render] |
| Bell and attention | **Edge** | Supports visual or audible bells and an optional taskbar or Dock flash. [Sound settings][terminal-sound] |
| Progress and completion | **Edge** | Detects progress in terminal output and advertises process-completion notifications. The README leaves notification triggers and platform coverage unspecified. [Terminal README][readme-terminal] |

## Tabs, split panes, and windows

| Feature | Mark | Observable behavior and source |
| --- | --- | --- |
| Tabbed sessions | **Core** | Opens a new terminal tab, switches between tabs, closes them, and reorders them. [New-tab shortcut][new-tab], [Tab actions][tab-actions] |
| Nested splits | **Core** | Hosts multiple terminals in a tab, split horizontally or vertically, with keyboard focus movement and resizing. [Terminal README][readme-terminal], [Pane shortcuts][pane-actions] |
| Mixed pane profiles | **Core** | Runs different profile types in one layout and can switch the active pane to another profile. [Maintainer tips][tips], [Pane shortcuts][pane-actions] |
| Tab recovery | **Core** | Can restore tabs at startup. Recovery can preserve profile and terminal display state where supported. The scope of live process reattachment across restarts remains unverified. [Startup settings][terminal-startup], [Local recovery state][local-recovery] |
| Tab lifecycle actions | **Edge** | Reopens the last closed tab and offers duplicate, rename, and restart actions. [Tab actions][tab-actions] |
| Pinning and MRU switching | **Edge** | Pins tabs and supports switching in most-recently-used order. [Tab actions][tab-actions], [v1.0.236 release][r236] |
| Pane rearrangement | **Edge** | Drags panes or tabs into new arrangements and can convert panes to tabs or combine tabs into a split. [Maintainer tips][tips] |
| Pane maximize and labels | **Edge** | Temporarily fills the tab with one pane or assigns a custom label to a pane. [Maintainer tips][tips], [v1.0.237 release][r237] |
| Mouse-following pane focus | **Edge** | Optionally activates a pane when the pointer enters it. [Pane settings][window-tabs] |
| Broadcast input | **Edge** | Sends typed input to all panes in the current split. [Maintainer tips][tips] |
| Saved pane layouts | **Edge** | Saves a split layout as a reusable profile, including mixed connection types. [Maintainer tips][tips] |
| Tab-strip placement and controls | **Edge** | Places tabs on any side, changes tab width, and controls visibility of tab indices, profile icons, and buttons. [Window settings][window-tabs] |
| Multiple windows and fullscreen | **Edge** | Opens another desktop window and toggles fullscreen. Cross-window tab dragging was still an open request when checked. [Window shortcuts][desktop-keys], [Tab actions][tab-actions], [Cross-window request][cross-window] |
| Quake-style docking | **Edge** | Shows or hides the terminal via a global shortcut. Docking can choose a screen edge and display, stay on top, or hide on focus loss. [Terminal README][readme-terminal], [Docking settings][docking] |
| Window close policy | **Edge** | Can close the window when its last tab closes. [Window settings][window-tabs] |

## Profiles and connections

| Feature | Mark | Observable behavior and source |
| --- | --- | --- |
| Saved and default profiles | **Core** | Creates reusable named profiles, lists built-in profiles, and chooses a default for new tabs. [Profiles settings][profiles] |
| Profile selector and quick connect | **Core** | Finds saved profiles and opens ad hoc connections using the selected or default connection provider. [Profile actions][tab-actions], [Profiles settings][profiles] |
| Groups, recents, and profile tree | **Edge** | Organizes profiles in nested groups, shows recent choices, and can display a profile sidebar. [Profiles settings][profiles], [v1.0.235 release][r235] |
| Profile defaults and presentation | **Edge** | Defines defaults by type and group, and sets profile colors, icons, and dynamic-title behavior. [Profiles settings][profiles], [Group settings][profile-group], [Profile editor][profile-edit] |
| Session-end behavior | **Edge** | Lets a profile keep or close a finished tab, or reconnect when supported. [Profile editor][profile-edit] |
| Local shell sessions | **Core** | Launches the user's local shell or a custom command with arguments, working directory, and environment. [Terminal README][readme-terminal], [Local profile settings][local-profile] |
| Local working-directory inheritance | **Edge** | Can open a new local shell in the active local session's directory when that directory can be determined. [Local profile behavior][local-cwd] |
| Windows shell integration | **Edge** | Supports PowerShell, WSL, Git Bash, Cygwin, MSYS2, Cmder, and CMD, with Clink completion for CMD and an optional bundled ConPTY. [README][readme], [Shell settings][shell-settings] |
| SSH2 connections | **Core** | Opens an interactive SSH session using a saved profile or ad hoc host and port. [SSH README][readme-ssh], [SSH profile settings][ssh-general] |
| SSH authentication | **Core** | Offers automatic, password, key, agent, and keyboard-interactive authentication. [SSH authentication settings][ssh-auth], [v1.0.237 release][r237] |
| SSH host verification | **Core** | Verifies server host keys by default and retains known hosts. [SSH settings][ssh-settings], [SSH defaults][ssh-defaults] |
| SSH client-config import | **Edge** | Imports hosts from OpenSSH configuration. Coverage of individual OpenSSH directives is unverified. [v1.0.236 release][r236], [SSH import provider][ssh-import] |
| SSH proxies and jump hosts | **Edge** | Can connect through a jump host, a proxy command, SOCKS, or HTTP CONNECT. [SSH connection settings][ssh-general] |
| SSH port forwarding | **Edge** | Configures local, remote, and dynamic SOCKS forwarding. [Port forwarding settings][ssh-ports] |
| X11 forwarding | **Edge** | Can carry remote X11 display traffic over SSH, with a local display override. [SSH advanced settings][ssh-advanced], [SSH settings][ssh-settings] |
| SSH agent forwarding | **Edge** | Can forward the agent into a remote session. The README names Pageant and Windows native OpenSSH Agent support. [SSH README][readme-ssh], [SSH advanced settings][ssh-advanced] |
| SSH connection tuning | **Edge** | Configures keepalives, connection timeout, remote TERM, algorithms, and compression. [SSH advanced settings][ssh-advanced] |
| SSH session reuse | **Edge** | Can reuse a connection for multiple tabs. [SSH advanced settings][ssh-advanced] |
| Remote working-directory recall | **Edge** | Can use a reported remote directory when duplicating or restoring tabs. Requires compatible remote shell reporting. [SSH advanced settings][ssh-advanced], [Working-directory wiki][cwd] |
| Login scripts | **Edge** | Runs expect-and-send steps, with exact or regex matching, for SSH, serial, and Telnet profiles. [Login script editor][login], [SSH settings][ssh-advanced], [Serial profile][serial-profile], [Telnet profile][telnet-profile] |
| Serial connections | **Core** | Opens a serial device directly or from a saved profile, with a selectable device and baud rate. [Serial README][readme-serial], [Serial settings][serial-profile] |
| Serial line settings | **Edge** | Configures data and stop bits, parity, hardware and software flow control, and optional slow byte sending. [Serial settings][serial-profile] |
| Serial stream modes | **Edge** | Supports readline input, byte-by-byte hex input, hexdump output, and input/output newline conversion. [Serial README][readme-serial], [Stream settings][stream] |
| Serial reconnect controls | **Edge** | Offers automatic reconnect and explicit connect, disconnect, and reconnect controls. [Serial README][readme-serial], [v1.0.235 release][r235] |
| Telnet connections | **Core** | Opens a direct or saved Telnet session with a configurable host and port. The provider defaults to port 23, while the editor shows a placeholder of 22. [Telnet profiles][telnet-types], [Telnet editor][telnet-profile] |
| Raw TCP connections | **Edge** | Provides a separate raw socket profile alongside the Telnet profile. [Telnet profiles][telnet-types] |

## Configuration and appearance

| Feature | Mark | Observable behavior and source |
| --- | --- | --- |
| YAML configuration | **Core** | Stores settings in `config.yaml`, with platform-specific locations. Settings exposes the file and defaults, with syntax validation and save/apply. [Config-file wiki][config], [Config editor][config-editor] |
| Remappable hotkeys | **Core** | Edits shortcuts for app commands and supports multi-chord bindings. Can launch a specific profile or open a group selector via a binding. [README][readme], [Hotkey settings][hotkey-settings], [Profile shortcuts][pane-actions] |
| Command selector | **Edge** | Opens a palette for invoking commands by name. [Tab actions][tab-actions], [Command API][command-api] |
| Terminal color schemes | **Core** | Selects built-in or custom ANSI palettes with foreground, background, selection, and cursor colors, with per-profile overrides. [Color-scheme wiki][colors], [Scheme editor][color-editor], [Local profile settings][local-profile] |
| Light/dark schemes and palette generation | **Edge** | Can select schemes by system appearance, force light or dark, or derive a 256-color palette from the base colors. [Color scheme settings][color-modes] |
| Font, spacing, and cursor | **Edge** | Adjusts font family, size, weight, fallback, line padding, cursor shape and blink, and contrast. [Appearance settings][appearance] |
| App theme and window styling | **Edge** | Sets app theme and CSS, frame style, opacity, and platform-dependent translucent backgrounds. [Appearance settings][appearance], [Window appearance][window-style], [v1.0.237 release][r237] |
| Built-in config sync | **Edge** | Uploads and downloads configuration through a Tabby Web instance. Supports automatic sync and selective portions unless the config is vault-encrypted. [Sync settings][sync] |
| Localization and accessibility | **Edge** | Chooses the UI language and can disable animations or change minimum contrast. [Application settings][app-settings] |

## Plugin system

| Feature | Mark | Observable behavior and source |
| --- | --- | --- |
| Plugin management | **Edge** | Searches and installs plugins and themes in Settings. Offers upgrade, enable/disable, and uninstall where applicable. [Plugin README][readme-plugins], [Plugin settings][plugin-settings] |
| Commands, menus, and toolbar | **Edge** | Adds commands, hotkeys, toolbar buttons, and tab context-menu entries. [Plugin guide][hacking], [Core plugin API][api] |
| Tabs, connections, and recovery | **Edge** | Adds tab types and profile providers, and supplies restoration logic for custom tabs. [Plugin guide][hacking], [Core plugin API][api] |
| Terminal decoration and I/O | **Edge** | Extends terminal behavior via decorators, stream middleware, and terminal context-menu providers. [Terminal plugin interfaces][terminal-api] |
| Themes and settings | **Edge** | Supplies app themes, terminal color schemes, configuration defaults, and settings tabs. [Core plugin API][api], [Terminal plugin interfaces][terminal-api], [Settings extension API][settings-api] |
| Community extensions | **Edge** | Examples include Docker sessions, output logging, keyword highlighting, and an SFTP tab extension. [Plugin README][readme-plugins] |

## Credentials, transfers, and distribution

| Feature | Mark | Observable behavior and source |
| --- | --- | --- |
| System keychain | **Edge** | Can save or forget a connection password through the OS keychain. [SSH authentication settings][ssh-auth] |
| Encrypted vault | **Edge** | Stores secrets such as SSH passwords and key passphrases behind a master passphrase, with search and secret management. [Vault wiki][vault], [Vault settings][vault-settings] |
| Encrypted configuration | **Edge** | Can move configuration into the vault and unlock it at app startup. [Vault wiki][vault], [Vault settings][vault-settings] |
| Built-in SFTP panel | **Edge** | Browses and filters remote files from an SSH session, creates directories, and transfers files or folders. The separately listed SFTP tab is a community extension. [SFTP panel][sftp], [Download actions][sftp-actions], [Plugin README][readme-plugins] |
| Zmodem transfers | **Edge** | Transfers files in-band through the terminal session. [README][readme], [v1.0.235 release][r235] |
| WinSCP handoff | **Edge** | Can open an external WinSCP SCP session when WinSCP is available. [SSH settings][ssh-settings], [v1.0.238 release][r238] |
| Desktop launch integration | **Edge** | Opens a terminal in a selected folder. The CLI can open by directory or profile, run a command, or paste stdin into an active tab. [Application settings][app-settings], [CLI options][cli] |
| Platform packages and portability | **Edge** | Publishes Windows, macOS, and Linux builds. Documents portable Windows mode with a sibling `data` directory. [Downloads][r238], [Portable README][readme-portable] |
| Updates and release notes | **Edge** | Offers release notes and update checks. In-app installation depends on the package. Linux and portable Windows use a release-page fallback for manual checks. [Application settings][app-settings], [Desktop update behavior][updates] |
| Tabby Web | **Edge** | Browser companion with hosted and self-hosted options. Desktop README names SSH, SFTP, and Telnet, while the Web repo's description also names serial. Browser serial availability and parity across deployments remain unverified. [Desktop README][readme], [Tabby Web README][web] |

[site]: https://tabby.sh/
[readme]: https://github.com/Eugeny/tabby/blob/v1.0.238/README.md
[readme-terminal]: https://github.com/Eugeny/tabby/blob/v1.0.238/README.md#terminal-features
[readme-ssh]: https://github.com/Eugeny/tabby/blob/v1.0.238/README.md#ssh-client
[readme-serial]: https://github.com/Eugeny/tabby/blob/v1.0.238/README.md#serial-terminal
[readme-portable]: https://github.com/Eugeny/tabby/blob/v1.0.238/README.md#portable
[readme-plugins]: https://github.com/Eugeny/tabby/blob/v1.0.238/README.md#plugins
[wiki]: https://github.com/Eugeny/tabby/wiki
[config]: https://github.com/Eugeny/tabby/wiki/Config-file
[colors]: https://github.com/Eugeny/tabby/wiki/Color-scheme-format
[cwd]: https://github.com/Eugeny/tabby/wiki/Shell-working-directory-reporting
[vault]: https://github.com/Eugeny/tabby/wiki/Vault-Encryption
[tips]: https://github.com/Eugeny/tabby/discussions/5259
[new-tab]: https://github.com/Eugeny/tabby/discussions/6257
[cross-window]: https://github.com/Eugeny/tabby/issues/3870
[r235]: https://github.com/Eugeny/tabby/releases/tag/v1.0.235
[r236]: https://github.com/Eugeny/tabby/releases/tag/v1.0.236
[r237]: https://github.com/Eugeny/tabby/releases/tag/v1.0.237
[r238]: https://github.com/Eugeny/tabby/releases/tag/v1.0.238
[api]: https://docs.tabby.sh/
[command-api]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-core/src/api/commands.ts
[hacking]: https://github.com/Eugeny/tabby/blob/v1.0.238/HACKING.md#plugins
[terminal-api]: https://github.com/Eugeny/tabby/tree/v1.0.238/tabby-terminal/src/api
[settings-api]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/api.ts
[frontend-title]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/frontends/xtermFrontend.ts#L192-L196
[frontend-unicode]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/frontends/xtermFrontend.ts#L209-L214
[frontend-mouse]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/frontends/xtermFrontend.ts#L629-L637
[terminal-defaults]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/config.ts
[terminal-render]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/terminalSettingsTab.component.pug#L1-L41
[terminal-input]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/terminalSettingsTab.component.pug#L43-L65
[terminal-clipboard]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/terminalSettingsTab.component.pug#L67-L173
[terminal-sound]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/terminalSettingsTab.component.pug#L175-L224
[terminal-startup]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/terminalSettingsTab.component.pug#L225-L246
[appearance]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/appearanceSettingsTab.component.pug
[backspace]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/inputProcessingSettings.component.pug
[search]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/searchPanel.component.pug
[stream]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/streamProcessingSettings.component.pug
[login]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/loginScriptsSettings.component.pug
[color-editor]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/colorSchemeSettingsForMode.component.pug
[color-modes]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-terminal/src/components/colorSchemeSettingsTab.component.pug
[linkifier]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-linkifier/README.md
[tab-actions]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-core/src/hotkeys.ts#L9-L85
[pane-actions]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-core/src/hotkeys.ts#L167-L294
[desktop-keys]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-electron/src/config.ts
[window-style]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/windowSettingsTab.component.pug#L1-L140
[docking]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/windowSettingsTab.component.pug#L142-L272
[window-tabs]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/windowSettingsTab.component.pug#L273-L421
[local-profile]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-local/src/components/localProfileSettings.component.pug
[local-recovery]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-local/src/components/terminalTab.component.ts#L78-L91
[local-cwd]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-local/src/profiles.ts#L49-L70
[shell-settings]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-local/src/components/shellSettingsTab.component.pug
[profiles]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/profilesSettingsTab.component.pug
[profile-edit]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/editProfileModal.component.pug
[profile-group]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/editProfileGroupModal.component.pug
[hotkey-settings]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/hotkeySettingsTab.component.pug
[config-editor]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/settingsTab.component.pug#L142-L176
[app-settings]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/settingsTab.component.pug#L1-L118
[sync]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/configSyncSettingsTab.component.pug
[vault-settings]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-settings/src/components/vaultSettingsTab.component.pug
[plugin-settings]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-plugin-manager/src/components/pluginsSettingsTab.component.pug
[ssh-general]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/components/sshProfileSettings.component.pug#L1-L107
[ssh-auth]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/components/sshProfileSettings.component.pug#L100-L195
[ssh-advanced]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/components/sshProfileSettings.component.pug#L207-L322
[ssh-settings]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/components/sshSettingsTab.component.pug
[ssh-defaults]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/config.ts
[ssh-import]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/profiles.ts#L61-L78
[ssh-ports]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/components/sshPortForwardingConfig.component.pug
[sftp]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/components/sftpPanel.component.pug
[sftp-actions]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-ssh/src/components/sftpPanel.component.ts#L161-L194
[serial-profile]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-serial/src/components/serialProfileSettings.component.pug
[telnet-profile]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-telnet/src/components/telnetProfileSettings.component.pug
[telnet-types]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-telnet/src/profiles.ts#L8-L59
[cli]: https://github.com/Eugeny/tabby/blob/v1.0.238/app/lib/cli.ts#L25-L80
[updates]: https://github.com/Eugeny/tabby/blob/v1.0.238/tabby-electron/src/services/updater.service.ts
[web]: https://github.com/Eugeny/tabby-web
