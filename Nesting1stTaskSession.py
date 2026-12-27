"""Share one nesting form across FreeCAD's document-specific Tasks pages."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui

_session = None


def open_panel(panel_class):
    global _session
    if App.ActiveDocument is None:
        App.newDocument("Nesting_Preview")
    if _session is not None:
        _session.attach()
        return None
    if Gui.Control.activeDialog():
        Gui.Control.showTaskView()
        return None

    panel = panel_class()
    try:
        Gui.Control.activeDialog(Gui.activeDocument())
    except TypeError:
        # Older FreeCAD releases share a single Tasks page across documents.
        Gui.Control.showDialog(panel)
    else:
        _session = _TaskSession(panel)
        _session.attach()
    return panel


class _TaskPage:
    """FreeCAD owns each wrapper. Only the visible one hosts the live form."""
    def __init__(self, session, name):
        self.session = session
        self.name = name
        self.form = QtGui.QWidget()
        self.layout = QtGui.QVBoxLayout(self.form)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.form.destroyed.connect(self._destroyed)

    def _destroyed(self):
        self.detach()
        if self.session.pages.get(self.name) is self:
            del self.session.pages[self.name]
            # An external closeDialog() bypasses reject(). Distinguish it
            # from a closing document after FreeCAD finishes the event.
            QtCore.QTimer.singleShot(0, self._check_close)

    def _check_close(self):
        if self.name in App.listDocuments() and self.name not in self.session.pages:
            self.session.close()

    def detach(self):
        # Qt emits destroyed before deleting child widgets. FreeCAD releases
        # the Tasks page before notifying Python about document deletion.
        if self.session.current is self:
            self.session.panel.form.setParent(None)
            self.session.current = None

    def isAllowedAlterDocument(self):
        return True

    def getStandardButtons(self):
        return self.session.panel.getStandardButtons()

    def reject(self):
        self.session.close()
        return True


class _TaskSession:
    def __init__(self, panel):
        self.panel = panel
        self.pages = {}
        self.current = None
        App.addDocumentObserver(self)

    def slotActivateDocument(self, doc):
        # Wait until FreeCAD has installed the new view and switched Tasks.
        QtCore.QTimer.singleShot(0, self.attach)

    def slotDeletedDocument(self, doc):
        page = self.pages.pop(doc.Name, None)
        if page is not None:
            page.detach()
        if not self.pages and not any(name != doc.Name for name in App.listDocuments()):
            self.close()

    def attach(self):
        if _session is not self or App.ActiveDocument is None:
            return
        name = App.ActiveDocument.Name
        page = self.pages.get(name)
        if page is None:
            if Gui.Control.activeDialog():
                return  # Do not replace another workbench's task.
            page = _TaskPage(self, name)
            self.pages[name] = page
            Gui.Control.showDialog(page)
        if self.current is not page:
            page.layout.addWidget(self.panel.form)
            self.panel.form.show()
            self.current = page
        Gui.Control.showTaskView()

    def close(self):
        global _session
        if _session is not self:
            return
        _session = None
        App.removeDocumentObserver(self)
        self.panel.shutdown()
        if self.current is not None:
            self.current.detach()
        for name in list(self.pages):
            if name in App.listDocuments():
                Gui.Control.closeDialog(Gui.getDocument(name))
        self.pages.clear()
        self.current = None
        self.panel.form.deleteLater()
