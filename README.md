# Dark Mode Switcher for Terminator

A Terminator plugin that switches between two Terminator profiles for light and dark mode.

You choose:

- **Light mode**, **Dark mode**, or **Follow system**
- the Terminator profile to use in light mode
- the Terminator profile to use in dark mode

A Terminator profile already includes the color scheme, palette, font, background, cursor colors, transparency, and other terminal appearance settings. Because of that, this plugin switches profiles instead of duplicating Terminator's existing color and palette UI.

## Features

- Force **Light mode** profile
- Force **Dark mode** profile
- **Follow system** dark/light mode where supported
- Switches all open Terminator terminals
- Uses normal Terminator profiles, so your existing profile settings work
- No external runtime dependency beyond Terminator and GTK/PyGObject

## Requirements

- Terminator 2.x using GTK 3
- Python GObject introspection packages used by Terminator
- A desktop environment exposing either:
  - GNOME `org.gnome.desktop.interface color-scheme`, or
  - GTK theme name / `gtk-application-prefer-dark-theme`

## Installation

Clone this repository:

```bash
git clone https://github.com/YOUR_USERNAME/dark-mode-switcher-terminator.git
cd dark-mode-switcher-terminator
```

Install the plugin into your user Terminator plugin directory:

```bash
mkdir -p ~/.config/terminator/plugins
cp dark_mode_switcher.py ~/.config/terminator/plugins/
```

Restart Terminator.

## Enable the plugin

1. Open Terminator.
2. Open **Preferences**.
3. Go to **Plugins**.
4. Enable **DarkModeSwitcher**.
5. Restart Terminator once more if the right-click menu item does not appear immediately.

## Usage

1. Create or edit your normal Terminator profiles:
   - **Preferences → Profiles → Colors** for color scheme and palette.
   - Configure font, background, transparency, cursor, etc. if needed.
2. Right-click inside a Terminator terminal.
3. Select **Dark Mode Switcher Settings…**.
4. Choose one mode:
   - **Light mode**
   - **Dark mode**
   - **Follow system**
5. Choose:
   - **Light mode profile**
   - **Dark mode profile**
6. Click **OK**.

## Recommended setup

Create two profiles, for example:

- `light` using **Solarized light** or **Gruvbox light**
- `dark` using **Solarized dark**, **Gruvbox dark**, or **White on black**

Then set:

- **Light mode profile** = `light`
- **Dark mode profile** = `dark`
- **Mode** = `Follow system`

## Testing from a Terminator source checkout

If you are testing with a local Terminator checkout, avoid connecting to an already-running installed Terminator process:

```bash
PYTHONPATH=/path/to/terminator /path/to/terminator/terminator -u
```

The `-u` flag disables DBus for that test run.

## Troubleshooting

### I do not see the plugin in Preferences → Plugins

Make sure the file is here:

```bash
ls ~/.config/terminator/plugins/dark_mode_switcher.py
```

Then restart Terminator.

### I see the plugin, but no right-click menu item

Enable the plugin in **Preferences → Plugins**, then restart Terminator.

### Follow system does not switch

Your desktop may not expose a supported dark/light setting. You can still force **Light mode** or **Dark mode** manually.

### The wrong colors are applied

Edit the selected Terminator profile in **Preferences → Profiles → Colors**. The plugin switches profiles; it does not override individual color or palette fields.

## License

GPL-2.0-only. See [LICENSE](LICENSE).
