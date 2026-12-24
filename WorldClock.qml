import QtQuick
import Quickshell
import Quickshell.Io
import qs.Ui

// World Clock bar widget. FT look: salmon/ink/claret/teal, serif panel.
// Zones/labels/12-24h/seconds come from
// ~/.config/omarchy-world-clock/config.json (see config.default.json).
BarWidget {
  id: root
  moduleName: "sumoward.world-clock"

  readonly property string program: decodeURIComponent(
    Qt.resolvedUrl("omarchy-world-clock").toString().replace(/^file:\/\//, ""))
  property var state: null
  property bool error: false
  property bool panelOpen: false
  readonly property bool dark: state !== null && state.theme === "dark"
  readonly property color paper: dark ? "#1a1817" : "#fff1e5"
  readonly property color ink: dark ? "#f2e8dd" : "#33302e"
  readonly property color claret: dark ? "#e56b8c" : "#990f3d"
  readonly property color teal: dark ? "#4db6c0" : "#0d7680"
  readonly property color muted: dark ? "#a89c8f" : "#6b6259"

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  function refresh() { if (!statusProcess.running) statusProcess.running = true }
  Component.onCompleted: refresh()

  Timer {
    interval: (root.state && root.state.showSeconds) ? 1000 : 15000
    repeat: true
    running: true
    onTriggered: root.refresh()
  }

  Process {
    id: statusProcess
    command: ["python3", root.program, "status", "--json"]
    stdout: StdioCollector {
      onStreamFinished: {
        if (!text.trim()) return
        try {
          root.state = JSON.parse(text)
          root.error = false
        } catch (e) {
          root.error = true
        }
      }
    }
    onExited: function(exitCode) {
      if (exitCode !== 0) root.error = true
    }
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: root.error || !root.state ? "World Clock" : root.state.bar
    tooltipText: root.error
      ? "World Clock helper failed. Try python3 omarchy-world-clock status in a terminal."
      : root.state ? root.state.tooltip : "World Clock is loading"
    onPressed: function(mouseButton) { root.panelOpen = !root.panelOpen }
  }

  // Panel: FT salmon paper, ink serif, claret day / teal night.
  PopupWindow {
    visible: root.panelOpen && root.state !== null
    anchor.window: root.QsWindow.window
    anchor.rect.x: root.x
    anchor.rect.y: root.height + 6
    implicitWidth: 360
    implicitHeight: panel.implicitHeight
    color: "transparent"
    Rectangle {
      id: panel
      anchors.fill: parent
      color: root.paper; border.color: root.ink; border.width: 1; radius: 4
      implicitHeight: column.implicitHeight + 24
      Column {
        id: column
        anchors { left: parent.left; right: parent.right; top: parent.top
                  margins: 12 }
        spacing: 6
        Text { text: "World Clock"; font.family: "Georgia, serif"
               font.pixelSize: 20; color: root.ink }
        Rectangle { width: parent.width; height: 2; color: root.claret }
        Repeater {
          model: root.state ? root.state.clocks : []
          Item {
            width: column.width
            height: Math.max(labelCol.implicitHeight, timeText.implicitHeight) + 4
            Column {
              id: labelCol
              anchors { left: parent.left; verticalCenter: parent.verticalCenter }
              width: parent.width - timeText.implicitWidth - 12
              Text {
                text: modelData.label
                font.family: "Georgia, serif"
                font.pixelSize: 15
                color: root.ink
                elide: Text.ElideRight
                width: parent.width
              }
              Text {
                text: modelData.day + " · " + modelData.offset
                font.pixelSize: 11
                color: root.muted
                elide: Text.ElideRight
                width: parent.width
              }
            }
            Text {
              id: timeText
              anchors { right: parent.right; verticalCenter: parent.verticalCenter }
              text: modelData.time
              font.family: "Georgia, serif"
              font.pixelSize: 20
              color: modelData.daytime ? root.claret : root.teal
            }
          }
        }
        Text { text: "Config: ~/.config/omarchy-world-clock/config.json"
               width: parent.width; elide: Text.ElideRight
               font.pixelSize: 10; color: root.muted }
      }
    }
  }
}
