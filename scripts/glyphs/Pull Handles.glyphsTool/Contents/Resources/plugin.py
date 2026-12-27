# encoding: utf-8
# SDK loader attribution is included in this bundle.
from math import hypot

import objc
from AppKit import NSEvent, NSEventModifierFlagOption, NSEventModifierFlagShift
from Foundation import NSPoint
from GlyphsApp import CURVE, LINE, OFFCURVE, GSNode
from GlyphsApp.plugins import SelectTool


def restore_handle_positions(layer, handles):
    if not handles:
        return
    if not hasattr(layer, "temporarilyDisableRounding"):
        # Glyphs 3 stores the displayed and unrounded coordinates separately.
        # Its two-position setter restores both and registers the change for Undo.
        for node, position, precise in handles:
            node._setPosition_precise_(position, precise)
        return
    previous = layer.temporarilyDisableRounding()
    layer.setTemporarilyDisableRounding_(True)
    try:
        for node, position, precise in handles:
            node.position = position
    finally:
        layer.setTemporarilyDisableRounding_(previous)


def adjacent_segment(nodes, center, step, closed):
    """Return up to two control points, nearest first, and the next knot."""
    controls = []
    for distance in (1, 2, 3):
        index = center + step * distance
        if not closed and not 0 <= index < len(nodes):
            return None
        neighbor = nodes[index % len(nodes)]
        if neighbor == nodes[center]:
            return None
        if neighbor.type == OFFCURVE:
            controls.append(neighbor)
            continue
        endpoint = nodes[center] if step < 0 else neighbor
        if (endpoint.type, len(controls)) not in ((LINE, 0), (CURVE, 2)):
            return None
        return controls, neighbor
    return None


class HandleDrag:
    @classmethod
    def at(cls, layer, node, single=False):
        if not isinstance(node, GSNode) or node.type not in (LINE, CURVE):
            return None
        path = node.parent
        if (path.parent != layer or path.isLocked() or layer.pyobjc_instanceMethods.locked()
                or layer.parent is None or layer.parent.pyobjc_instanceMethods.locked()):
            return None
        nodes = list(path.nodes)
        center = nodes.index(node)
        left = adjacent_segment(nodes, center, -1, path.closed)
        right = adjacent_segment(nodes, center, 1, path.closed)
        # A single pull can also start at either end of an open contour.
        open_start = single and not path.closed and center == 0
        open_end = single and not path.closed and center == len(nodes) - 1
        if ((left is None and not open_start) or (right is None and not open_end)
                or (left is None and right is None)):
            return None
        return cls(layer, path, node, left, right, single)

    def __init__(self, layer, path, node, left, right, single):
        self.layer, self.path, self.node = layer, path, node
        self.left, self.right = left, right
        self.single = single
        self.original_connection = node.pyobjc_instanceMethods.connection()
        self.original_types = []
        self.original_handles = []
        self.inserted = []
        self.glyph = layer.parent
        self.started = False

    def _inner(self, segment, incoming):
        controls, other = segment
        if controls:
            inner = controls[0]
            self.original_handles.append(
                (inner, inner.position, inner.pyobjc_instanceMethods.positionPrecise())
            )
            return inner
        center, far = self.node.position, other.position
        outer = GSNode(NSPoint((2 * far.x + center.x) / 3,
                               (2 * far.y + center.y) / 3), type=OFFCURVE)
        inner = GSNode(center, type=OFFCURVE)
        end = self.node if incoming else other
        index = list(self.path.nodes).index(end)
        if self.path.closed and index == 0:
            index = len(self.path.nodes)
        first, second = (outer, inner) if incoming else (inner, outer)
        for offset, control in enumerate((first, second)):
            self.path.nodes.insert(index + offset, control)
            self.inserted.append(control)
        self.original_types.append((end, end.type))
        end.type = CURVE
        return inner

    def _alignment(self, segment, dx, dy):
        controls, other = segment
        center = self.node.position
        # A curved segment may initially point away from its far knot.
        # Prefer its visible tangent, falling back to the chord for a zero handle.
        for target in [*controls[:1], other]:
            vx, vy = target.position.x - center.x, target.position.y - center.y
            length = hypot(vx, vy)
            if length:
                return (dx * vx + dy * vy) / length
        return 0.0

    def _pull_incoming(self, dx, dy):
        if self.left is None:
            return False
        if self.right is None:
            return True
        return self._alignment(self.left, dx, dy) > self._alignment(self.right, dx, dy)

    def _start(self, dx, dy):
        self.glyph.beginUndo()
        self.started = True
        if self.single:
            incoming = self._pull_incoming(dx, dy)
            segment = self.left if incoming else self.right
            # Break the smooth connection before moving a single control point.
            self.node.smooth = False
            self.single_handle = self._inner(segment, incoming)
            return
        center = self.node.position
        before, after = self.left[1].position, self.right[1].position
        # Choose the side nearest the initial pull and retain it if the
        # pointer rotates across the normal during the same gesture.
        ix, iy = center.x - before.x, center.y - before.y
        ox, oy = after.x - center.x, after.y - center.y
        il, ol = hypot(ix, iy) or 1, hypot(ox, oy) or 1
        tx, ty = ix / il + ox / ol, iy / il + oy / ol
        if hypot(tx, ty) < 1e-8:
            tx, ty = -iy, ix
        self.sign = 1 if dx * tx + dy * ty >= 0 else -1
        self.in_handle = self._inner(self.left, True)
        self.out_handle = self._inner(self.right, False)
        self.node.smooth = True

    def update(self, dx, dy):
        if not self.started:
            self._start(dx, dy)
        center = self.node.position
        if self.single:
            self.single_handle.position = NSPoint(center.x + dx, center.y + dy)
            return
        vx, vy = self.sign * dx, self.sign * dy
        self.in_handle.position = NSPoint(center.x - vx, center.y - vy)
        self.out_handle.position = NSPoint(center.x + vx, center.y + vy)

    def finish(self, cancel=False):
        if not self.started:
            return
        try:
            if cancel:
                for control in reversed(self.inserted):
                    self.path.nodes.remove(control)
                for endpoint, old_type in self.original_types:
                    endpoint.type = old_type
                restore_handle_positions(self.layer, self.original_handles)
                self.node.setConnection_(self.original_connection)
        finally:
            self.started = False
            self.glyph.endUndo()


class VTFPullHandlesTool(SelectTool):
    @objc.python_method
    def settings(self):
        self.name = "Pull Handles"
        self._icon = "PullHandles.pdf"
        self.drag = None
        self.native_mode = None

    @objc.python_method
    def stop_drag(self, cancel=False):
        drag, self.drag = self.drag, None
        if drag is not None:
            drag.finish(cancel)

    @objc.python_method
    def deactivate(self):
        self.native_mode = None
        self.stop_drag(cancel=True)

    def mouseDown_(self, event):
        self.stop_drag(cancel=True)
        self.native_mode = None
        view = self.editViewController().graphicView()
        layer = view.activeLayer()
        if layer is None:
            self.begin_native(event)
            return
        point = view.getActiveLocation_(event)
        target = self.elementAtPoint_atLayer_(point, layer)
        flags = event.modifierFlags()
        option = bool(flags & NSEventModifierFlagOption)
        shift = bool(flags & NSEventModifierFlagShift)
        on_curve = isinstance(target, GSNode) and target.type != OFFCURVE
        group = on_curve and target in layer.selection and len(layer.selection) > 1

        # Intercept only a pull on a knot. Glyphs owns all other mouse
        # sequences from press to release, including a marquee from empty space.
        if on_curve and not option and (shift or not group) and event.clickCount() == 1:
            self.drag = HandleDrag.at(layer, target, single=shift)
        if self.drag is None:
            self.begin_native(event, move=option and not (isinstance(target, GSNode) and target.type == OFFCURVE))
            return
        self.press = point
        self.screen_press = event.locationInWindow()
        if not shift:
            layer.selection = [target]
        view.setNeedsDisplay_(True)

    @objc.python_method
    def native_event(self, event):
        # Option chooses ordinary Select movement on a knot. Do not pass
        # Glyphs its separate Option-drag interpretation (e.g. duplication).
        flags = event.modifierFlags()
        if self.native_mode != "move" or not (flags & NSEventModifierFlagOption):
            return event
        return NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
            event.type(), event.locationInWindow(), flags & ~NSEventModifierFlagOption,
            event.timestamp(), event.windowNumber(), None, event.eventNumber(),
            event.clickCount(), event.pressure(),
        )

    @objc.python_method
    def begin_native(self, event, move=False):
        self.native_mode = "move" if move else "select"
        try:
            objc.super(VTFPullHandlesTool, self).mouseDown_(self.native_event(event))
        except Exception:
            self.native_mode = None
            raise

    @objc.python_method
    def track(self, event, release):
        drag = self.drag
        if drag is None:
            return
        try:
            view = self.editViewController().graphicView()
            if view.activeLayer() != drag.layer:
                self.stop_drag(cancel=True)
                return
            screen = event.locationInWindow()
            reach = hypot(screen.x - self.screen_press.x, screen.y - self.screen_press.y)
            if reach >= (0.5 if drag.started else 2.0):
                p = view.getActiveLocation_(event)
                if drag.single and not drag.started:
                    drag.layer.selection = [drag.node]
                drag.update(p.x - self.press.x, p.y - self.press.y)
            elif release and drag.started:
                self.stop_drag(cancel=True)
            elif release and drag.single:
                # A Shift-click toggles membership. A Shift-drag above
                # is the independent, one-sided handle gesture.
                drag.node.selected = not drag.node.selected
            if release:
                self.stop_drag()
            view.setNeedsDisplay_(True)
        except Exception:
            self.stop_drag(cancel=True)
            raise

    def mouseDragged_(self, event):
        if self.native_mode is not None:
            try:
                objc.super(VTFPullHandlesTool, self).mouseDragged_(self.native_event(event))
            except Exception:
                self.native_mode = None
                raise
            return
        self.track(event, release=False)

    def mouseUp_(self, event):
        if self.native_mode is not None:
            try:
                objc.super(VTFPullHandlesTool, self).mouseUp_(self.native_event(event))
            finally:
                self.native_mode = None
            return
        self.track(event, release=True)

    @objc.python_method
    def __file__(self):
        return __file__
