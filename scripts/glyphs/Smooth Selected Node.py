# MenuTitle: Smooth Selected Node
# encoding: utf-8

__doc__ = """Smooth the segments around the selected nodes. Run again on a fully smooth selection to make corners."""

from math import hypot

from objc import pyobjc_id
from Foundation import NSPoint
from GlyphsApp import CURVE, LINE, OFFCURVE, GSNode, Glyphs, Message


def one_third(start, end):
    return NSPoint(start.x + (end.x - start.x) / 3, start.y + (end.y - start.y) / 3)


def inner_handles(before, center, after, left, right):
    dx_in, dy_in = center.x - before.x, center.y - before.y
    dx_out, dy_out = after.x - center.x, after.y - center.y
    in_length, out_length = hypot(dx_in, dy_in), hypot(dx_out, dy_out)
    if not in_length or not out_length:
        raise ValueError("Remove coincident nodes before smoothing this corner.")

    tx = dx_in / in_length + dx_out / out_length
    ty = dy_in / in_length + dy_out / out_length
    norm = hypot(tx, ty)
    if norm < 1e-8:
        # A complete reversal has two possible normals. Use the left normal.
        tx, ty = -dy_in / in_length, dx_in / in_length
    else:
        tx, ty = tx / norm, ty / norm

    points = []
    for side, handle, length in ((-1, left, in_length), (1, right, out_length)):
        reach = length / 3
        if handle.type == OFFCURVE:
            reach = hypot(handle.position.x - center.x, handle.position.y - center.y) or reach
        points.append(NSPoint(center.x + side * reach * tx, center.y + side * reach * ty))
    return points


class SelectionEdit:
    """Plan against the original geometry before inserting any handles."""

    def __init__(self):
        self.lines = []
        self.moves = []
        self.to_smooth = []
        self.between_curves = []

    def plan_path(self, path, selected_ids):
        nodes = list(path.nodes)
        anchors = [i for i, n in enumerate(nodes) if n.type != OFFCURVE]
        new_handles = {}
        selected = [k for k, i in enumerate(anchors) if pyobjc_id(nodes[i]) in selected_ids]
        if not selected:
            return
        if path.isLocked():
            raise ValueError("Unlock the selected path first.")
        if any(n.type not in (LINE, CURVE, OFFCURVE) for n in nodes):
            raise ValueError("This script works with cubic outlines.")

        for k in selected:
            if len(nodes) < 3 or (not path.closed and k in (0, len(anchors) - 1)):
                continue
            i = anchors[k]
            node = nodes[i]
            left, right = nodes[i - 1], nodes[(i + 1) % len(nodes)]
            if left.type == OFFCURVE and right.type == OFFCURVE:
                self.between_curves.append(node)
                continue

            j = anchors[(k + 1) % len(anchors)]
            before, center, after = nodes[anchors[k - 1]].position, node.position, nodes[j].position
            incoming, outgoing = inner_handles(before, center, after, left, right)
            if left.type == OFFCURVE:
                self.moves.append((left, incoming))
            else:
                pair = new_handles.setdefault(i, [one_third(before, center), None])
                pair[1] = incoming
            if right.type == OFFCURVE:
                self.moves.append((right, outgoing))
            else:
                pair = new_handles.setdefault(j, [None, one_third(after, center)])
                pair[0] = outgoing
            self.to_smooth.append(node)

        # Insert from the end so all indices stay valid; append handles for
        # the closing segment to preserve the original first node.
        for i in sorted(new_handles, key=lambda i: i or len(nodes), reverse=True):
            self.lines.append((path, i or len(nodes), nodes[i], *new_handles[i]))

    def apply(self):
        make_corners = not self.to_smooth and all(n.smooth for n in self.between_curves)
        for path, index, end, first, second in self.lines:
            path.nodes.insert(index, GSNode(first, type=OFFCURVE))
            path.nodes.insert(index + 1, GSNode(second, type=OFFCURVE))
            end.type = CURVE
        for handle, position in self.moves:
            handle.position = position
        for node in self.to_smooth:
            node.smooth = True
        for node in self.between_curves:
            if make_corners or not node.smooth:
                node.toggleConnection_(True)


def main():
    font = Glyphs.font
    layers = list(font.selectedLayers) if font is not None and font.currentTab is not None else []
    if len(layers) != 1:
        Message("Smooth Selected Node", "Select outline nodes in one layer in Edit View.")
        return
    layer = layers[0]
    glyph = layer.parent
    if glyph.pyobjc_instanceMethods.locked() or layer.pyobjc_instanceMethods.locked():
        Message("Smooth Selected Node", "Unlock the glyph and layer first.")
        return
    selected_ids = {pyobjc_id(n) for n in layer.selection if isinstance(n, GSNode) and n.type != OFFCURVE}
    edit = SelectionEdit()
    try:
        for path in layer.paths:
            edit.plan_path(path, selected_ids)
        if not (edit.to_smooth or edit.between_curves):
            raise ValueError("Select at least one on-curve node with a segment on both sides.")
    except ValueError as exc:
        Message("Smooth Selected Node", str(exc))
        return

    # Glyphs 3 uses its normal grid. Glyphs 4 can keep fractional handles.
    disable_rounding = getattr(layer, "setTemporarilyDisableRounding_", None)
    rounding_state = layer.temporarilyDisableRounding() if disable_rounding else None
    glyph.beginUndo()
    try:
        if disable_rounding:
            disable_rounding(True)
        edit.apply()
    finally:
        try:
            if disable_rounding:
                disable_rounding(rounding_state)
        finally:
            glyph.endUndo()


if __name__ == "__main__":
    main()
