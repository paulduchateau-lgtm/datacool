"""Menu bar icon (AppKit through pyobjc, already installed for Apple Vision).

The application has no Dock icon (LSUIElement): the icon offers « Ouvrir
Datacool », the version and « Quitter ». Quitting stops the server, which
stops the job runner and the GLiNER child process.
"""

from pathlib import Path

import objc
from AppKit import (
    NSAlert,
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSImage,
    NSMenu,
    NSMenuItem,
    NSStatusBar,
    NSTerminateNow,
    NSVariableStatusItemLength,
    NSWorkspace,
)
from Foundation import NSURL, NSObject, NSTimer

from datacool.desktop.app import Server, open_interface


def alert(title: str, text: str) -> None:
    NSApplication.sharedApplication()
    panel = NSAlert.alloc().init()
    panel.setMessageText_(title)
    panel.setInformativeText_(text)
    panel.runModal()


class _Delegate(NSObject):
    server: Server | None = None
    log_path: Path | None = None
    opened = False
    stopping = False

    def openInterface_(self, _sender) -> None:  # noqa: N802 (AppKit selector)
        open_interface(self.server.url)

    def showLog_(self, _sender) -> None:  # noqa: N802
        NSWorkspace.sharedWorkspace().activateFileViewerSelectingURLs_([NSURL.fileURLWithPath_(str(self.log_path))])

    def quit_(self, _sender) -> None:
        NSApplication.sharedApplication().terminate_(None)

    def applicationShouldTerminate_(self, _app):  # noqa: N802 (also called at logout)
        if not self.stopping:
            self.stopping = True
            self.server.stop()
        return NSTerminateNow

    def tick_(self, _timer) -> None:
        """Opens the browser once the server answers; quits with a message
        if the server thread ended on its own."""
        if self.server.started and not self.opened:
            self.opened = True
            open_interface(self.server.url)
        if not self.server.alive and not self.stopping:
            self.stopping = True
            alert("Datacool s'est arrêté", f"Le journal se trouve dans {self.log_path}.")
            NSApplication.sharedApplication().terminate_(None)


def _item(title: str, action: str | None, target) -> NSMenuItem:  # type: ignore[no-untyped-def]
    item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, action, "")
    if action:
        item.setTarget_(target)
    else:
        item.setEnabled_(False)
    return item


def run(server: Server, version: str, log_path: Path) -> int:
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    delegate = _Delegate.alloc().init()
    delegate.server, delegate.log_path = server, log_path
    app.setDelegate_(delegate)

    status = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
    image = NSImage.imageWithSystemSymbolName_accessibilityDescription_("lock.shield", "Datacool")
    if image is not None:
        image.setTemplate_(True)  # follows the light or dark menu bar
        status.button().setImage_(image)
    else:
        status.button().setTitle_("Datacool")
    menu = NSMenu.alloc().init()
    menu.addItem_(_item("Ouvrir Datacool", "openInterface:", delegate))
    menu.addItem_(NSMenuItem.separatorItem())
    menu.addItem_(_item(f"Version {version}", None, delegate))
    menu.addItem_(_item("Afficher le journal", "showLog:", delegate))
    menu.addItem_(NSMenuItem.separatorItem())
    menu.addItem_(_item("Quitter Datacool", "quit:", delegate))
    status.setMenu_(menu)

    timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(0.25, delegate, "tick:", None, True)
    with objc.autorelease_pool():
        app.run()
    timer.invalidate()
    return 0
