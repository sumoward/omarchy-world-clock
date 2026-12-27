import QtQuick
import Quickshell
import Quickshell.Io
import qs.Ui

// World Clock bar widget. FT look: salmon/ink/claret/teal, serif panel.
// The helper reads zones, labels and time format from config.json.
BarWidget {
  id: root
  moduleName: "sumoward.world-clock"

  readonly property string program: decodeURIComponent(
    Qt.resolvedUrl("omarchy-world-clock").toString().replace(/^file:\/\//, ""))
  property var state: null
  property bool error: false
  property bool panelOpen: false
  readonly property bool showSeconds: state !== null && state.showSeconds === true
  readonly property string barStyle: state ? state.barStyle || "auto" : "auto"
  readonly property real barWidth: root.QsWindow.window ? root.QsWindow.window.width : 0
  readonly property int labelBudget: barWidth > 0
    ? Math.max(0, Math.max(160, Math.floor(barWidth * 0.28)) - 24)
    : 0
  readonly property bool dark: state !== null && state.theme === "dark"
  readonly property color paper: dark ? "#1a1817" : "#fff1e5"
  readonly property color ink: dark ? "#f2e8dd" : "#33302e"
  readonly property color claret: dark ? "#e56b8c" : "#990f3d"
  readonly property color teal: dark ? "#4db6c0" : "#0d7680"
  readonly property color muted: dark ? "#a89c8f" : "#6b6259"

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  function scheduleRefresh() {
    const period = root.showSeconds ? 1000 : 60000
    const delay = period - (Date.now() % period) + (root.showSeconds ? 25 : 50)
    refreshTimer.interval = Math.max(250, Math.min(60050, delay))
    refreshTimer.restart()
  }

  function refresh() {
    if (!statusProcess.running) statusProcess.running = true
    root.scheduleRefresh()
  }

  Component.onCompleted: refresh()
  onShowSecondsChanged: scheduleRefresh()

  Timer {
    id: refreshTimer
    onTriggered: root.refresh()
  }

  Process {
    id: statusProcess
    command: ["python3", root.program, "status", "--json"]
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          const parsed = text.trim() ? JSON.parse(text) : null
          if (!(parsed && typeof parsed === "object"
                && typeof parsed.bar === "string" && typeof parsed.barCompact === "string"
                && Array.isArray(parsed.clocks))) {
            root.error = true
            return
          }
          root.state = parsed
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

  TextMetrics {
    id: fullLabel
    font: compactLabel.font
    text: root.state ? root.state.bar : ""
  }

  TextMetrics {
    id: compactLabel
    font.family: button.fontFamily
    font.pixelSize: button.fontSize
    text: root.state ? root.state.barCompact : ""
    elide: Qt.ElideRight
    elideWidth: root.labelBudget
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: {
      if (root.error || !root.state) return "World Clock"
      if (root.barStyle === "compact") return compactLabel.text
      if (root.barStyle === "full" || root.barWidth <= 0
          || fullLabel.advanceWidth <= root.labelBudget) return fullLabel.text
      return compactLabel.advanceWidth <= root.labelBudget
        ? compactLabel.text : compactLabel.elidedText
    }
    tooltipText: root.error
      ? "World Clock helper failed. Try python3 omarchy-world-clock status in a terminal."
      : root.state ? root.state.tooltip : "World Clock is loading"
    onPressed: function(mouseButton) {
      const window = popup.anchor.window
      if (!root.panelOpen && window) {
        const point = window.contentItem.mapFromItem(
          button, (button.width - popup.implicitWidth) / 2, button.height + 6)
        popup.anchor.rect.x = Math.round(point.x)
        popup.anchor.rect.y = Math.round(point.y)
      }
      root.panelOpen = !root.panelOpen
    }
  }

  // Panel: FT salmon paper, ink serif, claret day / teal night.
  PopupWindow {
    id: popup
    visible: root.panelOpen && !root.error && root.state !== null
    anchor {
      window: root.QsWindow.window
      adjustment: PopupAdjustment.Slide
      edges: Edges.Top | Edges.Left
      gravity: Edges.Bottom | Edges.Right
    }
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
            readonly property color regionColor: modelData.color
              || (modelData.daytime ? root.claret : root.teal)
            width: column.width
            height: Math.max(labelCol.implicitHeight, timeText.implicitHeight) + 6
            Rectangle {
              id: accentBar
              anchors { left: parent.left; top: parent.top; bottom: parent.bottom; topMargin: 2; bottomMargin: 2 }
              width: 4
              radius: 2
              color: parent.regionColor
            }
            Column {
              id: labelCol
              anchors { left: accentBar.right; leftMargin: 8; verticalCenter: parent.verticalCenter }
              width: parent.width - timeText.implicitWidth - 24
              Text {
                text: modelData.label
                textFormat: Text.PlainText
                font.family: "Georgia, serif"
                font.pixelSize: 15
                color: root.ink
                elide: Text.ElideRight
                width: parent.width
              }
              Text {
                text: modelData.day + " · " + modelData.offset + " · " + (modelData.daytime ? "day" : "night")
                textFormat: Text.PlainText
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
              textFormat: Text.PlainText
              font.family: "Georgia, serif"
              font.pixelSize: 20
              color: parent.regionColor
            }
          }
        }
        Text { text: "Config: " + ((root.state && root.state.configPath)
                                  || "~/.config/omarchy-world-clock/config.json")
               textFormat: Text.PlainText
               width: parent.width; elide: Text.ElideRight
               font.pixelSize: 10; color: root.muted }
      }
    }
  }
}
