# Workstation tools

This is the desired tool inventory for new machines, not an installation script. Install the equivalents available on the machine's distribution, then run `./dev --machine home` (or `work`/`remote`) to link the configurations. Package names and setup commands may vary.

## Required

| Purpose                   | Tools                                                                                                | Notes                                                                                                                                                                      |
| ------------------------- | ---------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Core CLI                  | `git`, `curl`, `wget`, `unzip`, `fd`, `fzf`, `jq`, `uv`, build tools                                 | Used by the shell setup and local scripts.                                                                                                                                 |
| Desktop                   | `hyprland`, `waybar`, `rofi`, `dunst`, `hyprlock`                                                    | On Arch, use the official `waybar` package (currently 0.16.0), and use full system upgrades (`sudo pacman -Syu`) to keep libraries compatible. Locking is manual. |
| Wallpaper                 | `swaybg`                                                                                             | `.config/hypr/random-wallpaper.sh` picks a wallpaper on login.                                                                                                             |
| Screenshots and clipboard | `grim`, `slurp`, `wl-clipboard`                                                                      | Hyprland binds screenshot shortcuts and copies the result with `wl-copy`.                                                                                                  |
| Brightness                | `brightnessctl`                                                                                      | Used by the brightness keys.                                                                                                                                               |
| Audio and screen sharing  | `pipewire`, `pipewire-pulse`, `wireplumber`, `xdg-desktop-portal-hyprland`, `xdg-desktop-portal-gtk` | Waybar's audio module uses PulseAudio-compatible commands.                                                                                                                 |
| Native Qt apps            | `qt5-wayland`, `qt6-wayland`                                                                         | Package names vary by distribution.                                                                                                                                        |
| Fonts                     | a Nerd Font, Noto fonts (including emoji and CJK), Atkinson Hyperlegible Mono                        | Arch examples: `ttf-firacode-nerd`, `noto-fonts-emoji`, `noto-fonts-cjk`, `noto-fonts-extra`; `.local/bin/getfonts.sh` installs the additional fonts used by the dotfiles. |
| Shell                     | `zsh`, Oh My Zsh, `zsh-autosuggestions`, `zsh-syntax-highlighting`                                   | The two plugins go in the Oh My Zsh custom plugins directory.                                                                                                              |
| Desktop terminal workflow | Herdr | Home and work link `.config/herdr/config.toml` and the OpenCode integration. |
| CLI extras                | `x-cmd`                                                                                              | Loaded lazily by `.zshrc` when installed.                                                                                                                                 |

## Optional — wanted

These are chosen additions, not prerequisites for `./dev --machine <machine>`; install and set up the ones wanted on each machine.

| Purpose               | Tools             | Setup/use                                                                                            |
| --------------------- | ----------------- | ---------------------------------------------------------------------------------------------------- |
| Clipboard history     | `cliphist`        | Watch clipboard changes with `wl-paste --watch cliphist store`; select an entry using `cliphist list \| rofi -dmenu \| cliphist decode \| wl-copy`. |
| Persistent clipboard  | `wl-clip-persist` | Start it in the Wayland session to retain clipboard contents after the source app closes.            |
| Screen recording      | `wl-screenrec`    | Record video of a region or monitor when needed; screenshots already use `grim` and `slurp`.         |
| Warmer evening colors | `hyprsunset`      | Start it in the Wayland session with the desired temperature/schedule.                               |
| Terminal file manager | `yazi`            | Launch on demand.                                                                                    |
| Removable drives      | `udiskie`         | Start it in the Wayland session for automatic mounting.                                              |
| Android mirroring     | `scrcpy`          | Launch on demand with an Android device connected over USB.                                          |

## Other optional setups

| Purpose                 | Tools                                          | Notes                                                                                                                                |
| ----------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| AI commit messages      | Python 3, [fx](https://fx.sh/docs), Ollama | Run `fx login codex` to use your ChatGPT subscription with [`git-ac`](<code:.local/bin/git-ac#def main():>); no OpenAI API key is needed. Keep Ollama available for the [default-model fallback](<code:tests/git_ac_fx_test.py#def test_default_model_falls_back_to_ollama(workspace):>). Use `git ac -n -v` to check generation and timing without committing. |
| Mouse acceleration      | `maccel`, matching kernel headers, build tools | Follow the installer at [maccel.org](https://www.maccel.org/).                                                                       |
| Virtual machines        | QEMU, libvirt, OVMF, virt-manager, dnsmasq     | Set up the libvirt services/network and user permissions for the host distribution.                                                  |
| Stable Diffusion        | AUTOMATIC1111 Stable Diffusion Web UI          | Clone under `~/d`, install its compatible Python version, then run `webui.sh`; Forge is an optional remote/branch for that checkout. |
| OpenCode browser plugin | Chrome extension and broker                    | See [browser plugin setup](.config/opencode/browser-plugin-setup.md).                                                                |
| Visual companion        | [A Thousand Words](https://github.com/Gnarus-G/athousandwords) | See the build and service setup below. |

For local inference, see [Ollama GPU setup and troubleshooting](docs/ollama.md).

### Legacy tmux sessions

For gpakosz's `.tmux` setup, link its `.tmux.conf` as `~/.tmux.conf` before
the desktop installer links `.tmux.conf.local`.

In OpenCode, `/tmux-panes` lists panes and `/tmux-pane <index|%id|target>`
selects one. `@pane` captures the selection and `@pane:%351` captures a specific
pane by ID. Use `/tmux-help` for details. Only capture known safe output.

### A Thousand Words

Clone the repository into `~/athousandwords`. Follow its [build instructions](https://github.com/Gnarus-G/athousandwords#build-and-start), using `cargo build --locked --release` for the Rust binary.
Keep the checkout in place: the desktop launcher uses its Electron installation at runtime.

If Electron reports that its SUID sandbox helper is not configured, run:

```sh
sudo chown root:root "$HOME/athousandwords/node_modules/electron/dist/chrome-sandbox"
sudo chmod 4755 "$HOME/athousandwords/node_modules/electron/dist/chrome-sandbox"
```

Repeat this step if reinstalling Electron replaces the helper.

Run `./dev --machine home` or `./dev --machine work` to install the [CLI launcher](.local/bin/atw),
[application entry](.local/share/applications/athousandwords.desktop), and [user service](.config/systemd/user/athousandwords.service).
Then run:

```sh
systemctl --user daemon-reload
systemctl --user enable --now athousandwords.service
atw open
```

Under Hyprland `graphical-session.target` stays inactive, so the `work` Hyprland profile starts the service at login and the application entry starts it before opening the app. Use the upstream [connection instructions](https://github.com/Gnarus-G/athousandwords#mcp)
to give each agent conversation its own workspace.

The [remote OpenCode profile](profiles/remote/.config/opencode/opencode.json)
shares the host's `visuals` workspace across sessions. Run the upstream
[remote setup](https://github.com/Gnarus-G/athousandwords#agents-on-other-machines)
from the desktop using the remote's `hostname -f` as the SSH target so the
connection filename matches. Check `visuals` in `/mcps` on the remote.
