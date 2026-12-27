# MenuTitle: Smooth Selected Node
# encoding: utf-8

__doc__ = """Smooth both segments at one selected node. Toggle the connection when both are already curves."""

from math import hypot

from Foundation import NSPoint
from GlyphsApp import CURVE, LINE, OFFCURVE, GSNode, Glyphs, Message


def add_handles(path, end, first, second):
    """Turn the line ending at end into a cubic without shifting the contour start."""
    nodes = list(path.nodes)
    index = nodes.index(end) or len(nodes)
    path.nodes.insert(index, GSNode(position=first, type=OFFCURVE))
    path.nodes.insert(index + 1, GSNode(position=second, type=OFFCURVE))
    end.type = CURVE


def toggle_node_connection(path, node):
    nodes = list(path.nodes)
    index = nodes.index(node)
    if len(nodes) < 3 or (not path.closed and index in (0, len(nodes) - 1)):
        raise ValueError("Select a node with a segment on both sides.")
    if any(point.type not in (LINE, CURVE, OFFCURVE) for point in nodes):
        raise ValueError("This script works with cubic outlines.")

    left = nodes[index - 1]
    right = nodes[(index + 1) % len(nodes)]
    if left.type == OFFCURVE and right.type == OFFCURVE:
        node.toggleConnection_(True)
        return

    on_curve = [point for point in nodes if point.type != OFFCURVE]
    anchor_index = on_curve.index(node)
    before = on_curve[anchor_index - 1].position
    following = on_curve[(anchor_index + 1) % len(on_curve)]
    center, after = node.position, following.position
    dx_in, dy_in = center.x - before.x, center.y - before.y
    dx_out, dy_out = after.x - center.x, after.y - center.y
    in_length, out_length = hypot(dx_in, dy_in), hypot(dx_out, dy_out)
    if not in_length or not out_length:
        raise ValueError("Remove coincident nodes before smoothing this corner.")

    # Bisect the travel directions so both segments bend at a corner,
    # including a line meeting a curve that was tangent to that line.
    tx = dx_in / in_length + dx_out / out_length
    ty = dy_in / in_length + dy_out / out_length
    norm = hypot(tx, ty)
    if norm < 1e-8:
        # A complete reversal has two possible normals. Use the left normal.
        tx, ty = -dy_in / in_length, dx_in / in_length
    else:
        tx, ty = tx / norm, ty / norm

    for side, handle, length in ((-1, left, in_length), (1, right, out_length)):
        reach = length / 3
        if handle.type == OFFCURVE:
            reach = hypot(handle.position.x - center.x, handle.position.y - center.y) or reach
        inner = NSPoint(center.x + side * reach * tx, center.y + side * reach * ty)
        if handle.type == OFFCURVE:
            handle.position = inner
        elif side == -1:
            outer = NSPoint(before.x + dx_in / 3, before.y + dy_in / 3)
            add_handles(path, node, outer, inner)
        else:
            outer = NSPoint(after.x - dx_out / 3, after.y - dy_out / 3)
            add_handles(path, following, inner, outer)
    node.smooth = True


def main():
    font = Glyphs.font
    layers = list(font.selectedLayers) if font is not None and font.currentTab is not None else []
    if len(layers) != 1:
        Message("Smooth Selected Node", "Open one glyph in Edit View and select a corner node.")
        return
    layer = layers[0]
    selection = list(layer.selection)
    if len(selection) != 1 or not isinstance(selection[0], GSNode) or selection[0].type == OFFCURVE:
        Message("Smooth Selected Node", "Select one node on the outline.")
        return
    node = selection[0]
    path, glyph = node.parent, layer.parent
    if (path not in layer.paths or path.isLocked()
            or glyph.pyobjc_instanceMethods.locked() or layer.pyobjc_instanceMethods.locked()):
        Message("Smooth Selected Node", "Select a node on an unlocked foreground path.")
        return

    # Glyphs 3 uses its normal grid. Glyphs 4 can keep fractional handles.
    disable_rounding = getattr(layer, "setTemporarilyDisableRounding_", None)
    rounding_state = layer.temporarilyDisableRounding() if disable_rounding else None
    glyph.beginUndo()
    try:
        if disable_rounding:
            disable_rounding(True)
        toggle_node_connection(path, node)
    except ValueError as exc:
        Message("Smooth Selected Node", str(exc))
    finally:
        try:
            if disable_rounding:
                disable_rounding(rounding_state)
        finally:
            glyph.endUndo()


if __name__ == "__main__":
    main()
