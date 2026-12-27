# MenuTitle: Smooth Selected Node
# encoding: utf-8

__doc__ = """Toggle one selected node between corner and smooth, adding a cubic segment if needed."""

from math import hypot

from Foundation import NSPoint
from GlyphsApp import CURVE, LINE, OFFCURVE, GSNode, Glyphs, Message


def toggle_node_connection(path, node):
    """Edit one cubic outline in place, keeping its existing on-curve nodes."""
    nodes = list(path.nodes)
    index = nodes.index(node)
    if len(nodes) < 3 or (not path.closed and index in (0, len(nodes) - 1)):
        raise ValueError("Select a node with a segment on both sides.")
    if any(point.type not in (LINE, CURVE, OFFCURVE) for point in nodes):
        raise ValueError("This script works with cubic outlines.")
    next_index = (index + 1) % len(nodes)
    following = nodes[next_index]
    if node.type == CURVE or following.type == OFFCURVE:
        node.toggleConnection_(True)
        return

    previous = nodes[index - 1]
    before, center, after = previous.position, node.position, following.position
    incoming = (center.x - before.x, center.y - before.y)
    outgoing = (after.x - center.x, after.y - center.y)
    in_length, out_length = hypot(*incoming), hypot(*outgoing)
    if not in_length or not out_length:
        raise ValueError("Remove coincident nodes before smoothing this corner.")

    handle_length = min(in_length, out_length) / 3
    if next_index == 0:
        # Use the incoming edge at the wrap to keep the contour's first node.
        first = NSPoint(before.x + incoming[0] / 3, before.y + incoming[1] / 3)
        second = NSPoint(center.x - outgoing[0] * handle_length / out_length,
                         center.y - outgoing[1] * handle_length / out_length)
        end_index, end_node = index, node
    else:
        first = NSPoint(center.x + incoming[0] * handle_length / in_length,
                        center.y + incoming[1] * handle_length / in_length)
        second = NSPoint(after.x - outgoing[0] / 3, after.y - outgoing[1] / 3)
        end_index, end_node = next_index, following

    handles = [GSNode(position, type=OFFCURVE) for position in (first, second)]
    for offset, handle in enumerate(handles):
        path.nodes.insert(end_index + offset, handle)
    end_node.type = CURVE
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
