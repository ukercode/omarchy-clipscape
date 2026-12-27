import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import Quickshell
import Quickshell.Io

Item {
    id: root

    property var store: null
    property bool active: false
    property var savedClip: null
    property string destination: ""
    property string format: ""
    readonly property bool busy: savedClip !== null
    readonly property bool image: busy && savedClip.kind === "image"
    readonly property string extension: image ? savedClip.path.split(".").pop() : ""
    signal finished()

    property FileDialog saveAs: null

    function open(selected) {
        if (busy || !active || !root.Window.window) return
        savedClip = selected
        if (image) store.pendingImageSaves++
        // Qt's non-native dialog can retain a destroyed Quickshell window.
        // Give each save its own dialog and a fixed parent window.
        saveAs = dialogFactory.createObject(root, { parentWindow: root.Window.window })
        if (!saveAs) { finish(); return }
        saveAs.open()
    }

    function releaseDialog() {
        const dialog = saveAs
        saveAs = null
        dialog.destroy()
    }

    function finish() {
        if (image) store.pendingImageSaves--
        savedClip = null
        destination = ""
        finished()
    }

    Component.onDestruction: if (image && store) store.pendingImageSaves--

    function cancel() {
        if (saveAs) saveAs.reject()
        if (confirmReplace.visible) confirmReplace.reject()
    }

    function write(replace) {
        const args = ["python3", store.helper, "save-file", destination, format]
        if (image) args.push("--image", savedClip.path)
        if (replace) args.push("--replace", "1")
        writer.command = args
        writer.stdinEnabled = !image
        writer.running = true
    }

    component SaveDialog: FileDialog {
        title: root.image ? "Save Image" : "Save Text"
        fileMode: FileDialog.SaveFile
        // The picker is a layer-shell overlay; keep the Qt dialog on that surface.
        // Confirm against the final filename, after the helper adds its suffix.
        popupType: Popup.Item
        options: FileDialog.DontUseNativeDialog | FileDialog.DontConfirmOverwrite
        nameFilters: root.image ? ["Image (*." + root.extension + ")"]
                               : ["Plain text (*.txt)", "Markdown (*.md)"]
        onAccepted: {
            root.destination = String(selectedFile)
            root.format = root.image ? root.extension : (selectedNameFilter.index === 1 ? "md" : "txt")
            root.releaseDialog()
            root.write(false)
        }
        onRejected: {
            root.releaseDialog()
            root.finish()
        }
    }

    Component { id: dialogFactory; SaveDialog {} }

    Dialog {
        id: confirmReplace
        parent: Overlay.overlay
        anchors.centerIn: parent
        title: "Replace the existing file?"
        modal: true
        standardButtons: Dialog.Yes | Dialog.No
        onAccepted: root.write(true)
        onRejected: root.finish()
    }

    Process {
        id: writer
        onStarted: if (!root.image) {
            writer.write(root.savedClip.text)
            stdinEnabled = false
        }
        onExited: function(code) {
            if (code === 4) {
                if (root.active) confirmReplace.open()
                else root.finish()
                return
            }
            if (code !== 0) {
                const message = code === 2 && root.image ? "Use the original image extension when saving"
                                                        : "Could not save the clip"
                Quickshell.execDetached(["omarchy-notification-send", "Clipscape+", message])
            }
            root.finish()
        }
    }
}
