'''
Dark Mode Switcher for Terminator.

Switch Terminator profiles automatically based on light/dark mode.

Copyright (C) 2026 Yudis
License: GPL-2.0-only
'''

import gi

gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, Gio, GLib

import terminatorlib.plugin as plugin
from terminatorlib.config import Config
from terminatorlib.translation import _
from terminatorlib.util import err


AVAILABLE = ['DarkModeSwitcher']


class DarkModeSwitcher(plugin.MenuItem):
    '''Switch all open terminals between configured light and dark profiles.'''

    capabilities = ['terminal_menu']

    MODE_LIGHT = 'Light'
    MODE_DARK = 'Dark'
    MODE_AUTO = 'Auto'
    VALID_MODES = (MODE_LIGHT, MODE_DARK, MODE_AUTO)

    light_profile = ''
    dark_profile = ''
    mode = MODE_AUTO
    profiles = []
    change_cb = None

    conn_handles = []
    interface_settings = None
    interface_settings_conn_handle = None
    pending_apply_id = None

    def __init__(self):
        plugin.MenuItem.__init__(self)
        self.__class__.load_config()
        self.setup_theme_monitor()
        self.__class__.schedule_apply_settings()

    def callback(self, menuitems, menu, terminal):
        item = Gtk.MenuItem(_('Dark Mode Switcher Settings…'))
        item.connect('activate', self.do_menu_activate, terminal)
        menuitems.append(item)

    @staticmethod
    def setup_theme_monitor():
        def _on_theme_changed(*_args):
            if DarkModeSwitcher.mode != DarkModeSwitcher.MODE_AUTO:
                return

            is_dark = DarkModeSwitcher.is_dark_theme()
            DarkModeSwitcher.change_theme(is_dark)
            if callable(DarkModeSwitcher.change_cb):
                DarkModeSwitcher.change_cb(is_dark)

        settings = Gtk.Settings.get_default()
        if settings is not None and not DarkModeSwitcher.conn_handles:
            for property_name in (
                'notify::gtk-theme-name',
                'notify::gtk-application-prefer-dark-theme',
            ):
                DarkModeSwitcher.conn_handles.append(
                    settings.connect(property_name, _on_theme_changed)
                )

        if DarkModeSwitcher.interface_settings_conn_handle is not None:
            return

        try:
            schema_source = Gio.SettingsSchemaSource.get_default()
            if schema_source is None:
                return
            schema = schema_source.lookup('org.gnome.desktop.interface', True)
            if schema is None:
                return
            interface_settings = Gio.Settings.new('org.gnome.desktop.interface')
            if 'color-scheme' not in interface_settings.keys():
                return
        except Exception:
            return

        DarkModeSwitcher.interface_settings = interface_settings
        DarkModeSwitcher.interface_settings_conn_handle = interface_settings.connect(
            'changed::color-scheme',
            _on_theme_changed,
        )

    @staticmethod
    def teardown_theme_monitor():
        settings = Gtk.Settings.get_default()
        if settings is not None:
            for conn_handle in DarkModeSwitcher.conn_handles:
                settings.disconnect(conn_handle)
        DarkModeSwitcher.conn_handles = []
        if (
            DarkModeSwitcher.interface_settings is not None
            and DarkModeSwitcher.interface_settings_conn_handle is not None
        ):
            DarkModeSwitcher.interface_settings.disconnect(
                DarkModeSwitcher.interface_settings_conn_handle
            )
        DarkModeSwitcher.interface_settings = None
        DarkModeSwitcher.interface_settings_conn_handle = None

    def unload(self):
        self.__class__.teardown_theme_monitor()

    @staticmethod
    def system_prefers_dark():
        try:
            schema_source = Gio.SettingsSchemaSource.get_default()
            if schema_source is None:
                return None
            schema = schema_source.lookup('org.gnome.desktop.interface', True)
            if schema is None:
                return None
            settings = Gio.Settings.new('org.gnome.desktop.interface')
            if 'color-scheme' not in settings.keys():
                return None
            color_scheme = settings.get_string('color-scheme')
        except Exception:
            return None

        if color_scheme == 'prefer-dark':
            return True
        if color_scheme in ('default', 'prefer-light'):
            return False
        return None

    @staticmethod
    def is_dark_theme():
        system_prefers_dark = DarkModeSwitcher.system_prefers_dark()
        if system_prefers_dark is not None:
            return system_prefers_dark

        settings = Gtk.Settings.get_default()
        if settings is None:
            return False
        theme_name = settings.get_property('gtk-theme-name') or ''
        prefer_dark = settings.get_property('gtk-application-prefer-dark-theme')
        return 'dark' in theme_name.lower() or bool(prefer_dark)

    @staticmethod
    def apply_profile(profile_name):
        if not profile_name:
            return
        config = Config()
        if profile_name not in config.list_profiles():
            err('Dark Mode Switcher: profile "%s" does not exist' % profile_name)
            return

        terminator = plugin.Terminator()
        for term in terminator.terminals:
            # During plugin loading, Terminal may not be fully constructed yet.
            if getattr(term, 'terminalbox', None) is None:
                continue
            term.set_profile(term.get_vte(), profile_name)

    @staticmethod
    def change_theme(is_dark):
        profile_name = (
            DarkModeSwitcher.dark_profile
            if is_dark else DarkModeSwitcher.light_profile
        )
        DarkModeSwitcher.apply_profile(profile_name)

    @classmethod
    def apply_current_theme(cls):
        if cls.mode == cls.MODE_DARK:
            cls.change_theme(True)
        elif cls.mode == cls.MODE_LIGHT:
            cls.change_theme(False)
        else:
            cls.change_theme(cls.is_dark_theme())

    @classmethod
    def schedule_apply_settings(cls):
        if cls.pending_apply_id is None:
            cls.pending_apply_id = GLib.idle_add(cls.apply_settings_when_idle)

    @classmethod
    def apply_settings_when_idle(cls):
        cls.pending_apply_id = None
        cls.apply_current_theme()
        return False

    @classmethod
    def normalise_mode(cls, mode):
        if mode in cls.VALID_MODES:
            return mode
        return cls.MODE_AUTO

    @classmethod
    def current_profile(cls):
        terminator = plugin.Terminator()
        if terminator.terminals:
            return terminator.terminals[0].get_profile()
        return Config().get_profile()

    @classmethod
    def load_config(cls):
        config = Config()
        profiles = config.list_profiles()
        current_profile = cls.current_profile()
        cfg = config.plugin_get_config(cls.__name__) or {}

        # Accept older key names if users migrated from early development builds.
        cls.light_profile = cfg.get('light_profile', cfg.get('light', current_profile))
        cls.dark_profile = cfg.get('dark_profile', cfg.get('dark', current_profile))
        if cls.light_profile not in profiles:
            cls.light_profile = current_profile
        if cls.dark_profile not in profiles:
            cls.dark_profile = current_profile
        cls.mode = cls.normalise_mode(cfg.get('mode', cls.MODE_AUTO))

    @classmethod
    def save_config(cls, light_profile, dark_profile, mode):
        cls.light_profile = light_profile
        cls.dark_profile = dark_profile
        cls.mode = cls.normalise_mode(mode)

        config = Config()
        config.plugin_set_config(cls.__name__, {
            'light_profile': cls.light_profile,
            'dark_profile': cls.dark_profile,
            'mode': cls.mode,
        })
        config.save()
        cls.apply_current_theme()

    @classmethod
    def do_menu_activate(cls, _widget, terminal):
        terminator = plugin.Terminator()
        cls.profiles = terminator.config.list_profiles()
        cls.load_config()
        original = (cls.light_profile, cls.dark_profile, cls.mode)

        dialog = DarkModeSwitcherDialog(None, cls)
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            cls.save_config(
                dialog.light_profile_sel,
                dialog.dark_profile_sel,
                dialog.mode_sel,
            )
        else:
            cls.light_profile, cls.dark_profile, cls.mode = original
            cls.apply_current_theme()

        dialog.destroy()


class DarkModeSwitcherDialog(Gtk.Dialog):
    def __init__(self, parent, mgr):
        super().__init__(title=_('Dark Mode Switcher Settings'), parent=parent, flags=0)

        self.light_profile_sel = ''
        self.dark_profile_sel = ''
        self.mode_sel = mgr.mode
        self.profiles = []
        self.mgr = mgr

        box = self.get_content_area()
        self.box = box

        grid = Gtk.Grid()
        box.add(grid)
        grid.set_row_spacing(10)
        grid.set_column_spacing(10)
        grid.set_margin_top(20)
        grid.set_margin_bottom(5)
        grid.set_margin_start(20)
        grid.set_margin_end(20)
        self.set_default_size(460, 220)

        self.radio_light = Gtk.RadioButton.new_with_label_from_widget(
            None, _('Light mode'))
        self.radio_dark = Gtk.RadioButton.new_with_label_from_widget(
            self.radio_light, _('Dark mode'))
        self.radio_auto = Gtk.RadioButton.new_with_label_from_widget(
            self.radio_light, _('Follow system'))

        self.radio_light.mode_value = DarkModeSwitcher.MODE_LIGHT
        self.radio_dark.mode_value = DarkModeSwitcher.MODE_DARK
        self.radio_auto.mode_value = DarkModeSwitcher.MODE_AUTO

        self.radio_auto.set_tooltip_text(_('Follow the system dark/light setting'))
        for radio in (self.radio_light, self.radio_dark, self.radio_auto):
            radio.set_mode(False)

        button_box = Gtk.ButtonBox.new(Gtk.Orientation.HORIZONTAL)
        button_box.set_layout(Gtk.ButtonBoxStyle.EXPAND)
        button_box.pack_start(self.radio_light, True, True, 0)
        button_box.pack_start(self.radio_dark, True, True, 0)
        button_box.pack_start(self.radio_auto, True, True, 0)

        mode_label = Gtk.Label(label=_('Mode'))
        mode_label.set_halign(Gtk.Align.START)
        grid.attach(mode_label, 0, 0, 1, 1)
        grid.attach(button_box, 1, 0, 1, 1)

        light_label = Gtk.Label(label=_('Light mode profile'))
        dark_label = Gtk.Label(label=_('Dark mode profile'))
        light_label.set_halign(Gtk.Align.START)
        dark_label.set_halign(Gtk.Align.START)
        light_label.set_name('light_label')
        dark_label.set_name('dark_label')

        self.light_profile_combo = Gtk.ComboBoxText()
        self.dark_profile_combo = Gtk.ComboBoxText()

        grid.attach(light_label, 0, 1, 1, 1)
        grid.attach(self.light_profile_combo, 1, 1, 1, 1)
        grid.attach(dark_label, 0, 2, 1, 1)
        grid.attach(self.dark_profile_combo, 1, 2, 1, 1)
        self.light_profile_combo.set_hexpand(True)
        self.dark_profile_combo.set_hexpand(True)

        description = Gtk.Label(label=_(
            'Choose which Terminator profile is used for light mode and '
            'which profile is used for dark mode. Profiles include colors, '
            'palette, font, background, cursor, and other terminal settings.'
        ))
        description.set_line_wrap(True)
        description.set_halign(Gtk.Align.START)
        grid.attach(description, 0, 3, 2, 1)

        self.set_profile_list(mgr.profiles)
        self.set_profile_selection(mgr.light_profile, mgr.dark_profile)
        self.set_mode_selection(mgr.mode)

        mgr.change_cb = self.on_system_theme_changed

        self.light_profile_combo.connect('changed', self.on_light_profile_changed)
        self.dark_profile_combo.connect('changed', self.on_dark_profile_changed)
        self.radio_light.connect('toggled', self.on_mode_toggled)
        self.radio_dark.connect('toggled', self.on_mode_toggled)
        self.radio_auto.connect('toggled', self.on_mode_toggled)

        self.add_button(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL)
        self.add_button(Gtk.STOCK_OK, Gtk.ResponseType.OK)
        self.connect('response', self.on_dialog_response)
        self.add_css()
        self.show_all()

    def set_profile_list(self, profiles):
        self.light_profile_combo.remove_all()
        self.dark_profile_combo.remove_all()
        self.profiles = profiles
        for name in profiles:
            self.light_profile_combo.append_text(name)
            self.dark_profile_combo.append_text(name)

    def set_profile_selection(self, light_profile, dark_profile):
        if light_profile in self.profiles:
            self.light_profile_combo.set_active(self.profiles.index(light_profile))
        if dark_profile in self.profiles:
            self.dark_profile_combo.set_active(self.profiles.index(dark_profile))

    def set_mode_selection(self, mode):
        self.box.set_name(mode)
        if mode == DarkModeSwitcher.MODE_AUTO:
            self.radio_auto.set_active(True)
            active_mode = (
                DarkModeSwitcher.MODE_DARK
                if self.mgr.is_dark_theme() else DarkModeSwitcher.MODE_LIGHT
            )
            self.box.set_name(active_mode)
        elif mode == DarkModeSwitcher.MODE_LIGHT:
            self.radio_light.set_active(True)
        else:
            self.radio_dark.set_active(True)

    def add_css(self):
        css = b'''
        #dark_label, #light_label {
            padding: 0px 15px;
        }
        #Dark #dark_label,
        #Light #light_label {
            background-color: rgba(0, 255, 0, 0.2);
            border-radius: 8px;
            padding: 0px 15px;
        }
        '''
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(css)
        screen = Gdk.Screen.get_default()
        Gtk.StyleContext.add_provider_for_screen(
            screen, css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def selected_profile_for_mode(self, mode):
        if mode == DarkModeSwitcher.MODE_DARK:
            return self.dark_profile_combo.get_active_text()
        return self.light_profile_combo.get_active_text()

    def preview_if_currently_active(self, changed_mode):
        active_mode = self.mode_sel
        if active_mode == DarkModeSwitcher.MODE_AUTO:
            active_mode = (
                DarkModeSwitcher.MODE_DARK
                if self.mgr.is_dark_theme() else DarkModeSwitcher.MODE_LIGHT
            )
        if active_mode == changed_mode:
            self.mgr.apply_profile(self.selected_profile_for_mode(active_mode))

    def on_light_profile_changed(self, _widget):
        self.preview_if_currently_active(DarkModeSwitcher.MODE_LIGHT)

    def on_dark_profile_changed(self, _widget):
        self.preview_if_currently_active(DarkModeSwitcher.MODE_DARK)

    def on_system_theme_changed(self, is_dark):
        active_mode = DarkModeSwitcher.MODE_DARK if is_dark else DarkModeSwitcher.MODE_LIGHT
        self.box.set_name(active_mode)

    def on_mode_toggled(self, widget):
        if not widget.get_active():
            return
        self.mode_sel = widget.mode_value
        active_mode = self.mode_sel
        self.box.set_name(active_mode)
        if self.mode_sel == DarkModeSwitcher.MODE_AUTO:
            active_mode = (
                DarkModeSwitcher.MODE_DARK
                if self.mgr.is_dark_theme() else DarkModeSwitcher.MODE_LIGHT
            )
            self.box.set_name(active_mode)
        self.mgr.mode = self.mode_sel
        self.mgr.apply_profile(self.selected_profile_for_mode(active_mode))

    def on_dialog_response(self, dialog, response_id):
        self.mgr.change_cb = None
        self.light_profile_sel = self.light_profile_combo.get_active_text()
        self.dark_profile_sel = self.dark_profile_combo.get_active_text()
