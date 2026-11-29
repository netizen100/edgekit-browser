#!/usr/bin/env python3
# EdgeKit - an Edge-style browser (GTK 4 + WebKit 6)
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("WebKit", "6.0")
from gi.repository import Gtk, WebKit, Gdk, GLib

HOME = "https://www.google.com"
NEWTAB = """<!doctype html><html><head><meta charset=utf-8><title>New tab</title><style>
body{margin:0;height:100vh;font-family:Segoe UI,Ubuntu,sans-serif;color:#fff;
background:linear-gradient(135deg,#0b3a6e,#1f6fb8 45%,#6a3fb5);display:flex;flex-direction:column;align-items:center}
.top{width:100%;display:flex;justify-content:space-between;padding:14px 22px;box-sizing:border-box;font-size:14px;opacity:.9}
h1{font-weight:300;margin:12vh 0 18px;font-size:34px}
form{width:min(620px,85vw)}
input{width:100%;box-sizing:border-box;padding:14px 22px;border-radius:26px;border:0;font-size:17px;outline:none;box-shadow:0 4px 16px rgba(0,0,0,.3)}
.tiles{display:grid;grid-template-columns:repeat(4,96px);gap:14px;margin-top:34px}
.tiles a{background:rgba(255,255,255,.15);backdrop-filter:blur(8px);border-radius:12px;height:96px;display:flex;flex-direction:column;
align-items:center;justify-content:center;color:#fff;text-decoration:none;font-size:13px}
.tiles a:hover{background:rgba(255,255,255,.28)}
.tiles b{width:40px;height:40px;border-radius:50%;background:#fff;color:#1f6fb8;display:flex;align-items:center;justify-content:center;font-size:20px;margin-bottom:8px}
</style></head><body>
<div class=top><span>EdgeKit</span><span id=clock></span></div>
<h1 id=hi>Hello, Aero</h1>
<form action="https://www.google.com/search"><input name=q placeholder="Search the web" autofocus></form>
<div class=tiles>
<a href="https://www.youtube.com"><b>Y</b>YouTube</a><a href="https://www.google.com"><b>G</b>Google</a>
<a href="https://github.com"><b>H</b>GitHub</a><a href="https://www.wikipedia.org"><b>W</b>Wikipedia</a>
<a href="https://flathub.org"><b>F</b>Flathub</a><a href="https://scratch.mit.edu"><b>S</b>Scratch</a>
<a href="https://www.minecraft.net"><b>M</b>Minecraft</a><a href="https://ubuntu.com"><b>U</b>Ubuntu</a></div>
<script>function t(){var d=new Date();document.getElementById('clock').textContent=d.toLocaleTimeString([], {hour:'numeric',minute:'2-digit'});
var h=d.getHours();document.getElementById('hi').textContent=(h<12?'Good morning':h<18?'Good afternoon':'Good evening')+', Aero'}t();setInterval(t,10000)</script>
</body></html>"""
CSS = b"""
window { background: #202020; }
.tabbar { background: #202020; padding: 6px 6px 0 6px; }
.tab { background: #2b2b2b; color: #ddd; border-radius: 8px 8px 0 0; padding: 4px 10px; margin-right: 2px; min-width: 140px; }
.tab.active { background: #3a3a3a; color: white; }
.toolbar { background: #3a3a3a; padding: 6px; }
.toolbar button { background: transparent; color: #eee; border-radius: 6px; min-width: 32px; }
.toolbar button:hover { background: #4a4a4a; }
entry.url { background: #2b2b2b; color: white; border-radius: 18px; padding: 4px 14px; border: 1px solid #555; }
entry.url:focus { border-color: #3b9cf5; }
"""

class Tab:
    def __init__(self, app, url):
        self.app = app
        self.view = WebKit.WebView()
        self.view.set_vexpand(True)
        self.btn = Gtk.Box(spacing=6)
        self.btn.add_css_class("tab")
        self.label = Gtk.Label(label="New tab", hexpand=True, xalign=0)
        self.label.set_max_width_chars(18); self.label.set_ellipsize(3)
        close = Gtk.Button(label="✕"); close.add_css_class("flat")
        close.connect("clicked", lambda *_: app.close_tab(self))
        click = Gtk.GestureClick(); click.connect("pressed", lambda *_: app.select(self))
        self.btn.add_controller(click)
        self.btn.append(self.label); self.btn.append(close)
        self.view.connect("notify::title", self.on_title)
        self.view.connect("notify::uri", lambda *_: app.sync(self))
        if url: self.view.load_uri(url)
        else: self.view.load_html(NEWTAB, "about:blank")

    def on_title(self, *_):
        self.label.set_text(self.view.get_title() or "New tab")
        if self.app.current is self:
            self.app.win.set_title((self.view.get_title() or "") + " - EdgeKit")

class EdgeKit(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="com.edgekit.io")
        self.tabs, self.current = [], None

    def do_activate(self):
        prov = Gtk.CssProvider(); prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov, 800)
        self.win = Gtk.ApplicationWindow(application=self, title="EdgeKit", default_width=1100, default_height=720)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.tabbar = Gtk.Box(); self.tabbar.add_css_class("tabbar")
        self.tabstrip = Gtk.Box(); self.tabbar.append(self.tabstrip)
        plus = Gtk.Button(label="+"); plus.add_css_class("flat")
        plus.connect("clicked", lambda *_: self.new_tab(None)); self.tabbar.append(plus)
        bar = Gtk.Box(spacing=4); bar.add_css_class("toolbar")
        for icon, fn in [("go-previous-symbolic", lambda: self.current.view.go_back()),
                         ("go-next-symbolic", lambda: self.current.view.go_forward()),
                         ("view-refresh-symbolic", lambda: self.current.view.reload()),
                         ("go-home-symbolic", lambda: self.current.view.load_uri(HOME))]:
            b = Gtk.Button(icon_name=icon); b.connect("clicked", lambda _b, f=fn: f()); bar.append(b)
        self.url = Gtk.Entry(hexpand=True, placeholder_text="Search or enter web address")
        self.url.add_css_class("url"); self.url.connect("activate", self.go)
        bar.append(self.url)
        menu = Gtk.Button(icon_name="open-menu-symbolic"); bar.append(menu)
        self.stack = Gtk.Stack(vexpand=True)
        root.append(self.tabbar); root.append(bar); root.append(self.stack)
        self.win.set_child(root)
        keys = Gtk.ShortcutController()
        keys.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Control>t"),
            Gtk.CallbackAction.new(lambda *_: self.new_tab(None) or True)))
        keys.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Control>w"),
            Gtk.CallbackAction.new(lambda *_: self.close_tab(self.current) or True)))
        self.win.add_controller(keys)
        self.new_tab(None)
        self.win.present()

    def new_tab(self, url):
        t = Tab(self, url); self.tabs.append(t)
        self.tabstrip.append(t.btn); self.stack.add_child(t.view); self.select(t)

    def select(self, t):
        self.current = t
        for x in self.tabs:
            (x.btn.add_css_class if x is t else x.btn.remove_css_class)("active")
        self.stack.set_visible_child(t.view); self.sync(t)

    def close_tab(self, t):
        if len(self.tabs) == 1: self.win.close(); return
        i = self.tabs.index(t); self.tabs.remove(t)
        self.tabstrip.remove(t.btn); self.stack.remove(t.view)
        self.select(self.tabs[max(0, i - 1)])

    def sync(self, t):
        if t is self.current:
            u = t.view.get_uri() or ""
            self.url.set_text("" if u.startswith("about:") else u)

    def go(self, entry):
        text = entry.get_text().strip()
        if " " in text or "." not in text:
            url = "https://www.google.com/search?q=" + GLib.uri_escape_string(text, None, True)
        elif "://" not in text:
            url = "https://" + text
        else:
            url = text
        self.current.view.load_uri(url)

if __name__ == "__main__":
    EdgeKit().run(None)
