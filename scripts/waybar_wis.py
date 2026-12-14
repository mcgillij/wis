#!/usr/bin/python
"""Waybar status and quick capture for While I Sleep."""
import html
import json
import subprocess
import sys
import textwrap

import wislib


def preview(path):
    try:
        with path.open(encoding='utf-8', errors='replace') as stream:
            content = stream.read(2048).strip()
    except OSError:
        return path.name
    heading, _, body = content.partition('\n')
    title = heading.removeprefix('# ').strip()
    body = ' '.join(body.split())
    message = body if body.startswith(title) else f'{title} — {body}' if body else title
    return textwrap.fill(message or path.name, 64, max_lines=2, placeholder='…')


def status():
    items = wislib.active_inbox_items()
    count = len(items)
    lines = [f'<b>While I Sleep · {count} queued</b>', '']
    lines.extend('• ' + html.escape(preview(p)) for p in items[:10])
    if not count:
        lines.append('Queue empty')
    if count > 10:
        lines.append(f'… and {count - 10} more')
    lines += ['', '<small>Click to add  ·  Right-click for dashboard</small>']
    return {'text': '' + (f' {count}' if count else ''), 'tooltip': '\n'.join(lines),
            'class': 'queued' if count else 'idle'}


def capture():
    import gi
    gi.require_version('Gdk', '3.0')
    gi.require_version('Gtk', '3.0')
    gi.require_version('GtkLayerShell', '0.1')
    from gi.repository import Gdk, Gtk, GtkLayerShell as layer

    window = Gtk.Window(title='While I Sleep')
    layer.init_for_window(window)
    layer.set_namespace(window, 'wis-capture')
    layer.set_layer(window, layer.Layer.OVERLAY)
    layer.set_keyboard_mode(window, layer.KeyboardMode.EXCLUSIVE)
    for edge in (layer.Edge.TOP, layer.Edge.RIGHT):
        layer.set_anchor(window, edge, True)
        layer.set_margin(window, edge, 8)
    window.set_default_size(560, -1)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=12)
    window.add(box)
    hint = Gtk.Label(label='  While I Sleep     ·     Enter to queue     ·     Esc to cancel', xalign=0)
    entry = Gtk.Entry(placeholder_text='What should I research tonight?')
    box.add(hint)
    box.add(entry)

    def submit(field):
        message = field.get_text().strip()
        if not message:
            return
        try:
            wislib.write_inbox_item(message[:72], message)
        except OSError as exc:
            hint.set_text(f'Could not queue: {exc.strerror}')
            return
        window.destroy()

    def keypress(widget, event):
        if event.keyval == Gdk.KEY_Escape:
            widget.destroy()
            return True
        return False

    entry.connect('activate', submit)
    window.connect('key-press-event', keypress)
    window.connect('destroy', Gtk.main_quit)
    window.show_all()
    entry.grab_focus()
    Gtk.main()


if __name__ == '__main__':
    if sys.argv[1:] == ['add']:
        capture()
        subprocess.run(['pkill', '-RTMIN+13', '-x', 'waybar'], check=False)
    else:
        print(json.dumps(status(), ensure_ascii=False))
