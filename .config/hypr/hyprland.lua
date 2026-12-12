local mainMod = "SUPER"
local utils = require("utils")

utils.per_rig_profile("home", function()
  local mainMonitor = "desc:GIGA-BYTE TECHNOLOGY CO. LTD. GS34WQC 24072B000412"
  -- Monitors: ultrawide main on top, secondary centered below it
  hl.monitor({
    output = mainMonitor,
    mode = "3440x1440@120",
    position = "0x0",
    scale = 1,
  })

  hl.monitor({
    output = "",
    mode = "preferred",
    position = "760x1440",
    scale = 1,
  })

  hl.on("hyprland.start", function()
    hl.dispatch(hl.dsp.focus({ monitor = mainMonitor }))
    -- XWayland games use the X11 primary output for their default resolution.
    local monitor = hl.get_monitor(mainMonitor)
    if monitor then
      hl.exec_cmd("xrandr --output " .. monitor.name .. " --primary")
    end
  end)
end)

hl.on("hyprland.start", function()
  hl.exec_cmd("gsettings set org.gnome.desktop.interface color-scheme prefer-dark")
  hl.exec_cmd("waybar")
  hl.exec_cmd("nm-applet --indicator")
  hl.exec_cmd('sh "$HOME/.config/hypr/random-wallpaper.sh"')
  -- Hyprland does not activate graphical-session.target itself, so units that are
  -- WantedBy it (vype, wayscriber, atw) start here, after the session env is exported.
  hl.exec_cmd(
    "systemctl --user import-environment WAYLAND_DISPLAY DISPLAY HYPRLAND_INSTANCE_SIGNATURE XDG_CURRENT_DESKTOP"
      .. " && systemctl --user start hyprland-session.target")
end)

hl.on("hyprland.shutdown", function()
  hl.exec_cmd("systemctl --user stop hyprland-session.target")
end)

hl.config({
  animations = { enabled = false },
  binds = { window_direction_monitor_fallback = false },
  misc = { disable_hyprland_logo = true },
  input = {
    accel_profile = "flat",
    force_no_accel = true,
    focus_on_close = 1,
  },
})

local scratchpad = require("scratchpad")
scratchpad.setup("Whatever", mainMod .. " + T", 0.5, 0.5)

utils.per_rig_profile("work", function()
  scratchpad.setup("Work", mainMod .. " + SHIFT + T", 0.8, 0.8, {
    command = "ghostty --gtk-single-instance=false --title=Work --title-report=false -e herdr --remote moon-oma-compute1.grid.ransky.io",
  })

  hl.config({
    input = {
      touchpad = {
        natural_scroll = true, -- tweak to taste
        tap_to_click = true,
        disable_while_typing = true,
      },
    },
  })

  -- Todos as the Mynd PWA window
  scratchpad.setup("Todos", mainMod .. " + SHIFT + U", 0.5, 0.7, {
    command = "google-chrome --profile-directory=Default --app-id=gihbcihffcakeinimjdnfmimileelame",
    class = "chrome-gihbcihffcakeinimjdnfmimileelame-Default",
  })
end)

utils.per_rig_profile("home", function()
  scratchpad.setup("Work", mainMod .. " + SHIFT + T", 0.8, 0.8)

  -- Todos as the Mynd PWA window (same app LeftWM launches)
  scratchpad.setup("Todos", mainMod .. " + SHIFT + U", 0.5, 0.7, {
    command = "chromium --profile-directory=Default --app-id=hcenedefeplinmokonjlppanijfggjja",
    class = "chrome-hcenedefeplinmokonjlppanijfggjja-Default",
  })
end)

hl.window_rule({
  name = "picture-in-picture",
  match = { title = "^Picture-in-Picture$" },
  float = false,
})

hl.bind(mainMod .. " + D", hl.dsp.exec_cmd("rofi -show drun"))
-- Wayscriber overlay; F9 belongs to vype push-to-talk.
hl.bind(mainMod .. " + SHIFT + D", hl.dsp.exec_cmd("wayscriber --daemon-toggle"))
hl.bind("XF86Display", hl.dsp.exec_cmd("wayscriber --daemon-toggle"))
hl.bind("ALT + Up", function()
  hl.dispatch(hl.dsp.window.cycle_next({ next = false }))
  hl.dispatch(hl.dsp.window.bring_to_top())
end)
hl.bind("ALT + Down", function()
  hl.dispatch(hl.dsp.window.cycle_next({ next = true }))
  hl.dispatch(hl.dsp.window.bring_to_top())
end)
hl.bind(mainMod .. " + H", hl.dsp.focus({ monitor = "-1" }))
hl.bind(mainMod .. " + L", hl.dsp.focus({ monitor = "+1" }))
hl.bind(mainMod .. " + Print",
  hl.dsp.exec_cmd(
    'file="$HOME/Pictures/Screenshots/$(date +%Y-%m-%d_%H-%M-%S.png)"; mkdir -p "$HOME/Pictures/Screenshots" && grim "$file" && wl-copy --type image/png < "$file"'))
hl.bind(mainMod .. " + SHIFT + S",
  hl.dsp.exec_cmd(
    'file="$HOME/Pictures/Screenshots/$(date +%Y-%m-%d_%H-%M-%S.png)"; mkdir -p "$HOME/Pictures/Screenshots" && grim -g "$(slurp)" "$file" && wl-copy --type image/png < "$file"'))
hl.bind(mainMod .. " + SHIFT + W",
  hl.dsp.exec_cmd(
    [[geometry=$(hyprctl activewindow -j | jq -er 'select(.at and .size) | "\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"') && file="$HOME/Pictures/Screenshots/$(date +%Y-%m-%d_%H-%M-%S.png)" && mkdir -p "$HOME/Pictures/Screenshots" && grim -g "$geometry" "$file" && wl-copy --type image/png < "$file"]]))
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("/usr/bin/sg video -c 'brightnessctl set 5%-'"), { repeating = true })
hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd("/usr/bin/sg video -c 'brightnessctl set +5%'"), { repeating = true })
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"))
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), { repeating = true })
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { repeating = true })
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"))
-- Vype push-to-talk: vyped can't see keys on Wayland, so the compositor drives it.
hl.bind("F9", hl.dsp.exec_cmd("$HOME/.local/bin/vypec start"))
hl.bind("F9", hl.dsp.exec_cmd("$HOME/.local/bin/vypec stop"),
  -- transparent: wtype's keystrokes would otherwise shadow the release bind.
  { release = true, transparent = true })
-- Reload doesn't re-run hyprland.start, so reroll the wallpaper here too.
hl.bind(mainMod .. " + SHIFT + R", hl.dsp.exec_cmd(
  "hyprctl reload && pkill -USR2 -x waybar; sh \"$HOME/.config/hypr/random-wallpaper.sh\""))
hl.bind(mainMod .. " + CTRL + L", hl.dsp.exec_cmd("hyprlock"))
hl.bind(mainMod .. " + F", hl.dsp.window.fullscreen())
hl.bind(mainMod .. " + SHIFT + Q", hl.dsp.window.close())
hl.bind(mainMod .. " + SHIFT + X", hl.dsp.exit())

for i = 1, 9 do
  local workspace = hl.get_workspace(i)
  hl.workspace_rule({
    workspace = tostring(i),
    monitor = workspace and workspace.monitor and workspace.monitor.name,
    persistent = true,
  })
  hl.bind(mainMod .. " + " .. i, hl.dsp.focus({ workspace = i, on_current_monitor = true }))
  hl.bind(mainMod .. " + SHIFT + " .. i, hl.dsp.window.move({ workspace = i, follow = false }))
end
