// Run with bash tests/test_save_dialog.sh in an isolated Quickshell config.
import QtQuick
import Quickshell
import "picker"

ShellRoot {
    id: test
    property var host: null
    property int pendingImageSaves: 0
    property int finishes: 0
    readonly property string helper: Quickshell.env("HOME") + "/clipscape"

    Component {
        id: windowFactory
        Window { width: 800; height: 600; visible: true }
    }

    ClipSaveDialog {
        id: saver
        store: test
        active: true
        onFinished: test.finishes++
    }

    function check(ok, message) {
        if (!ok) {
            console.error(message)
            Qt.exit(1)
            throw new Error(message)
        }
    }

    Timer {
        property int step: 0
        interval: 100
        running: true
        repeat: true
        onTriggered: {
            switch (step++) {
            case 0:
            case 4:
                test.host = windowFactory.createObject(test)
                saver.parent = test.host.contentItem
                break
            case 1:
                saver.open({ kind: "image", path: "test.png" })
                test.check(test.pendingImageSaves === 1, "image is not protected")
                break
            case 2:
                test.check(saver.saveAs.visible, "image dialog did not open")
                saver.cancel()
                test.check(!saver.busy && !saver.saveAs && test.pendingImageSaves === 0,
                           "cancel did not release image and dialog")
                break
            case 3:
                saver.parent = null
                test.host.destroy()
                break
            case 5:
                saver.open({ kind: "text", text: "example" })
                break
            case 6:
                test.check(saver.saveAs.visible && saver.saveAs.parentWindow === test.host,
                           "text dialog did not open on replacement window")
                saver.saveAs.reject()
                test.check(!saver.busy && !saver.saveAs && test.finishes === 2,
                           "rejection did not finish exactly once")
                break
            case 7:
                saver.open({ kind: "text", text: "example" })
                saver.saveAs.selectedFile = "file://" + Quickshell.env("HOME") + "/example.txt"
                // Simulate the picker returning a selection. Calling accept()
                // would replace it with the offscreen UI's empty filename.
                saver.saveAs.accepted()
                test.check(!saver.saveAs, "accepted dialog was retained")
                break
            case 8:
                if (saver.busy) { step--; return }
                test.check(test.finishes === 3, "save did not finish exactly once")
                console.log("Save dialog regression passed")
                Qt.quit()
            }
        }
    }
}
