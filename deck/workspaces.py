#!/usr/bin/python3
"""Keep desktop 1 exclusive to Deck, including after drag and IPC moves."""

import i3ipc


def enforce(ipc, event=None):
    # Read the current layout, since the originating event can predate a Sway
    # rule or represent a whole group of windows moved in a single operation.
    commands = []
    tree = ipc.get_tree()
    focused = tree.find_focused()
    for workspace in tree.workspaces():
        for view in workspace.descendants():
            if not (view.pid or view.app_id or view.window):
                continue
            home = view.app_id == "deck-home"
            if home == (workspace.num == 1):
                continue
            destination = 1 if home else 2
            commands.append(f"[con_id={view.id}] move container to workspace number {destination}")
            if home:
                commands.append(f"[con_id={view.id}] layout splith")
                if focused and focused.type == "workspace" and focused.num == 1:
                    commands.append(f"[con_id={view.id}] focus")
    if commands:
        ipc.command("; ".join(commands))


if __name__ == "__main__":
    connection = i3ipc.Connection()
    for trigger in (
        "window::new",
        "window::move",
        "window::floating",
        "workspace::rename",
        "workspace::reload",
    ):
        connection.on(trigger, enforce)
    enforce(connection)
    connection.main()
