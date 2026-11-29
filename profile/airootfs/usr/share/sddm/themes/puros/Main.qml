import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Effects
import SddmComponents 2.0 as Sddm

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#0C0C0C"

    readonly property color ink: "#000000"
    readonly property color surface: "#181818"
    readonly property color surface2: "#242424"
    readonly property color txt: "#F5F5F5"
    readonly property color dim: "#A8A8A8"
    readonly property color primary: "#FFFFFF"
    readonly property color accent: "#D0D0D0"
    readonly property color errCol: "#E0E0E0"
    property int sessionIndex: sessionModel.lastIndex
    // 0-2 power buttons, 3 greeting, 4 password, 5 login button, 6 wrong password, 7 checking, 8 the speech bubble
    readonly property var words: ({
        "ru": ["Выключить", "Перезагрузить", "Сон", "Привет", "Пароль", "Войти →",
               "Грр! Неверный пароль", "Проверяю лапки…", "Это твоя PurOS. Входи, хороший мальчик~"],
        "en": ["Shut down", "Restart", "Sleep", "Hi", "Password", "Log in →",
               "Grr! Wrong password", "Checking paws…", "This is your PurOS. Log in, good boy~"],
        "pl": ["Wyłącz", "Uruchom ponownie", "Uśpij", "Cześć", "Hasło", "Zaloguj →",
               "Grr! Złe hasło", "Sprawdzam łapki…", "To twoja PurOS. Zaloguj się, grzeczny~"],
        "es": ["Apagar", "Reiniciar", "Suspender", "Hola", "Contraseña", "Entrar →",
               "¡Grr! Contraseña incorrecta", "Revisando patitas…", "Esta es tu PurOS. ¡Entra, buen chico~"] })
    readonly property var labels: words[Qt.locale().name.substring(0, 2)] || words["en"]
    readonly property string fallbackAvatar: "/usr/share/puros/avatars/puros-paw.png"

    Repeater {
        id: users
        model: userModel
        delegate: Item { property string icon: model.icon || ""; property string realName: model.realName || "" }
    }

    Sddm.TextConstants { id: textConstants }

    Connections {
        target: sddm
        function onLoginFailed() {
            password.text = ""
            message.text = root.labels[6]
            message.color = root.errCol
            shake.start()
            password.forceActiveFocus()
        }
        function onLoginSucceeded() {
            message.text = "Умница! 🐾"
        }
    }

    Image {
        anchors.fill: parent
        source: config.background
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: 0.22 }

    Canvas {
        id: page
        anchors.fill: parent
        readonly property real topX: Math.max(width * 0.47, 660)
        readonly property real botX: Math.max(width * 0.40, 600)
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"), w = width, h = height
            c.reset()
            c.beginPath(); c.moveTo(0, 0); c.lineTo(topX, 0); c.lineTo(botX, h); c.lineTo(0, h); c.closePath()
            c.fillStyle = "rgba(12, 12, 12, 0.94)"; c.fill()
            // monochrome halftone dots growing towards the slanted edge
            c.fillStyle = "#2E2E2E"
            for (var y = 10; y < h; y += 18) {
                var edge = topX + (botX - topX) * y / h
                for (var x = edge - 300; x < edge - 14; x += 18) {
                    var r = 1 + 3.2 * (x - (edge - 300)) / 300
                    c.beginPath(); c.arc(x, y, r, 0, 2 * Math.PI); c.fill()
                }
            }
            c.lineWidth = 10; c.strokeStyle = "#000000"
            c.beginPath(); c.moveTo(topX, 0); c.lineTo(botX, h); c.stroke()
            c.lineWidth = 3; c.strokeStyle = "#FFFFFF"
            c.beginPath(); c.moveTo(topX + 7, 0); c.lineTo(botX + 7, h); c.stroke()
        }
    }

    Row {
        visible: parent.height >= 900
        x: parent.width * 0.04
        y: parent.height * 0.05
        spacing: 12
        Image { source: "/usr/share/puros/puros-logo.png"; height: 44; width: 44; fillMode: Image.PreserveAspectFit; smooth: true }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: "Pur<font color='#BDBDBD'>OS</font>"
            textFormat: Text.RichText
            color: "#FFFFFF"
            font.family: "Dela Gothic One"
            font.pixelSize: 30
        }
    }

    Image {
        id: mascot
        source: config.mascot
        height: parent.height * 0.62
        fillMode: Image.PreserveAspectFit
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: parent.width * 0.06
        smooth: true
        visible: config.showMascot === "true"
    }

    Column {
        anchors.left: parent.left
        anchors.leftMargin: parent.width * 0.09
        anchors.verticalCenter: parent.verticalCenter
        spacing: 18

        Text {
            id: clock
            color: root.txt
            font.family: "Dela Gothic One"
            font.pixelSize: 104
            style: Text.Outline
            styleColor: root.ink
            text: Qt.formatTime(new Date(), "HH:mm")
            Timer { interval: 1000; running: true; repeat: true; onTriggered: clock.text = Qt.formatTime(new Date(), "HH:mm") }
        }
        Text {
            color: root.accent
            font.family: "Nunito"
            font.weight: Font.Bold
            font.pixelSize: 24
            text: Qt.locale().toString(new Date(), "dddd, d MMMM")
        }

        Item { width: 1; height: 6 }

        Item {
            width: bubble.width + 6
            height: bubble.height + 26
            Rectangle {
                x: 5; y: 5
                width: bubble.width; height: bubble.height; radius: bubble.radius
                color: root.ink
            }
            Rectangle {
                id: bubble
                width: Math.min(bubbleText.implicitWidth + 40, 440)
                height: bubbleText.implicitHeight + 26
                radius: 20
                color: "#F5F5F5"
                border.color: root.ink
                border.width: 3
                Text {
                    id: bubbleText
                    anchors.centerIn: parent
                    width: Math.min(implicitWidth, 400)
                    wrapMode: Text.WordWrap
                    text: root.labels[8]
                    color: root.ink
                    font.family: "Nunito"
                    font.weight: Font.Black
                    font.pixelSize: 19
                }
            }
            Canvas {  // tail + liquid latex drips along bottom of bubble
                x: 0; y: bubble.height - 4
                width: bubble.width; height: 28
                onWidthChanged: requestPaint()
                onPaint: {
                    var c = getContext("2d"), w = width
                    c.reset()
                    var drips = [[0.32, 6, 15], [0.54, 8, 20], [0.76, 5, 13], [0.89, 7, 17]]
                    c.fillStyle = "#F5F5F5"; c.strokeStyle = "#000000"; c.lineWidth = 3
                    // tail
                    c.beginPath(); c.moveTo(36, 0); c.lineTo(44, 22); c.lineTo(64, 0); c.closePath()
                    c.fill(); c.stroke()
                    // latex drips
                    for (var i = 0; i < drips.length; i++) {
                        var cx = w * drips[i][0], r = drips[i][1], h = drips[i][2]
                        c.beginPath()
                        c.moveTo(cx - r * 1.4, 0)
                        c.quadraticCurveTo(cx - r * 0.7, h * 0.45, cx - r, h - r * 0.3)
                        c.arc(cx, h - r * 0.2, r, Math.PI, 0, true)
                        c.quadraticCurveTo(cx + r * 0.7, h * 0.45, cx + r * 1.4, 0)
                        c.fill(); c.stroke()
                        c.fillRect(cx - r * 1.2, -1, r * 2.4, 3)
                    }
                }
            }
        }

        Rectangle {
            id: card
            width: 440
            height: form.implicitHeight + 48
            radius: 22
            color: root.surface
            border.color: "#E0E0E0"
            border.width: 3

            Rectangle {
                z: -1
                x: 6; y: 6
                width: parent.width; height: parent.height
                radius: parent.radius
                color: root.ink
            }

            Canvas {  // liquid latex drips hanging from bottom border of login card
                anchors.left: parent.left
                anchors.right: parent.right
                y: parent.height - 4
                height: 24
                onWidthChanged: requestPaint()
                onPaint: {
                    var c = getContext("2d"), w = width
                    c.reset()
                    var drips = [[0.10, 7, 16], [0.24, 5, 11], [0.42, 8, 21], [0.63, 6, 13], [0.79, 8, 19], [0.91, 5, 11]]
                    c.fillStyle = "#181818"; c.strokeStyle = "#E0E0E0"; c.lineWidth = 3
                    for (var i = 0; i < drips.length; i++) {
                        var cx = w * drips[i][0], r = drips[i][1], h = drips[i][2]
                        c.beginPath()
                        c.moveTo(cx - r * 1.4, 0)
                        c.quadraticCurveTo(cx - r * 0.65, h * 0.45, cx - r, h - r * 0.25)
                        c.arc(cx, h - r * 0.2, r, Math.PI, 0, true)
                        c.quadraticCurveTo(cx + r * 0.65, h * 0.45, cx + r * 1.4, 0)
                        c.fill(); c.stroke()
                        c.fillRect(cx - r * 1.25, -2, r * 2.5, 5)
                    }
                }
            }

            SequentialAnimation {
                id: shake
                NumberAnimation { target: card; property: "x"; to: card.x + 14; duration: 50 }
                NumberAnimation { target: card; property: "x"; to: card.x - 14; duration: 80 }
                NumberAnimation { target: card; property: "x"; to: card.x; duration: 50 }
            }

            ColumnLayout {
                id: form
                anchors.fill: parent
                anchors.margins: 24
                spacing: 12

                RowLayout {
                    spacing: 16
                    Item {
                        id: avatar
                        implicitWidth: 84
                        implicitHeight: 84
                        property var entry: users.count > 0 ? users.itemAt(user.currentIndex) : null
                        Image {
                            id: face
                            anchors.fill: parent
                            source: avatar.entry && avatar.entry.icon ? avatar.entry.icon : root.fallbackAvatar
                            onStatusChanged: if (status === Image.Error && source != root.fallbackAvatar) source = root.fallbackAvatar
                            sourceSize: Qt.size(168, 168)
                            fillMode: Image.PreserveAspectCrop
                            smooth: true
                            visible: false
                        }
                        Rectangle { id: faceMask; anchors.fill: parent; radius: width / 2; visible: false; layer.enabled: true }
                        MultiEffect {
                            anchors.fill: parent
                            source: face
                            maskEnabled: true
                            maskSource: faceMask
                            maskThresholdMin: 0.5
                            maskSpreadAtMin: 1.0
                        }
                        Rectangle { anchors.fill: parent; radius: width / 2; color: "transparent"; border.color: root.primary; border.width: 3 }
                    }
                    ColumnLayout {
                        spacing: 0
                        Text {
                            text: "<b style='color:#FFFFFF'>Pur</b><b style='color:#BDBDBD'>OS</b>"
                            textFormat: Text.RichText
                            font.family: "Nunito"
                            font.pixelSize: 30
                        }
                        Text {
                            text: root.labels[3] + ", " + (avatar.entry && avatar.entry.realName ? avatar.entry.realName : user.currentText) + " 🐾"
                            color: root.accent
                            font.family: "Nunito"
                            font.weight: Font.Bold
                            font.pixelSize: 16
                        }
                    }
                }

                ComboBox {
                    id: user
                    Layout.fillWidth: true
                    model: userModel
                    textRole: "name"
                    currentIndex: userModel.lastIndex
                    font.family: "Nunito"
                    font.pixelSize: 17
                    background: Rectangle { radius: 14; color: root.surface2; border.color: user.activeFocus ? root.primary : "#484848"; border.width: 3 }
                    contentItem: Text { leftPadding: 14; text: user.displayText; color: root.txt; font: user.font; verticalAlignment: Text.AlignVCenter }
                    implicitHeight: 50
                }

                TextField {
                    id: password
                    Layout.fillWidth: true
                    implicitHeight: 50
                    echoMode: TextInput.Password
                    placeholderText: root.labels[4]
                    placeholderTextColor: root.dim
                    color: root.txt
                    font.family: "Nunito"
                    font.pixelSize: 17
                    leftPadding: 14
                    focus: true
                    background: Rectangle { radius: 14; color: root.surface2; border.color: password.activeFocus ? root.primary : "#484848"; border.width: 3 }
                    Keys.onReturnPressed: login()
                    Keys.onEnterPressed: login()
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    ComboBox {
                        id: session
                        Layout.fillWidth: true
                        model: sessionModel
                        textRole: "name"
                        currentIndex: root.sessionIndex
                        onActivated: root.sessionIndex = currentIndex
                        font.family: "Nunito"
                        font.pixelSize: 14
                        implicitHeight: 44
                        background: Rectangle { radius: 12; color: root.surface2; border.color: session.activeFocus ? root.primary : "#484848"; border.width: 3 }
                        contentItem: Text { leftPadding: 12; text: session.displayText; color: root.dim; font: session.font; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
                    }
                    Button {
                        id: go
                        implicitWidth: 130
                        implicitHeight: 44
                        onClicked: login()
                        contentItem: Text { text: root.labels[5]; font.family: "Nunito"; font.weight: Font.Black; font.pixelSize: 16; color: root.ink; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        background: Rectangle { radius: 12; color: go.down ? "#CCCCCC" : root.primary; border.color: root.ink; border.width: 3 }
                    }
                }

                Text {
                    id: message
                    Layout.fillWidth: true
                    text: " "
                    color: root.dim
                    font.family: "Nunito"
                    font.pixelSize: 14
                }
            }
        }
    }

    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 28
        spacing: 18
        Repeater {
            model: [
                { icon: "icons/power.svg", label: root.labels[0], action: function () { sddm.powerOff() }, enabled: sddm.canPowerOff },
                { icon: "icons/reboot.svg", label: root.labels[1], action: function () { sddm.reboot() }, enabled: sddm.canReboot },
                { icon: "icons/sleep.svg", label: root.labels[2], action: function () { sddm.suspend() }, enabled: sddm.canSuspend }
            ]
            delegate: Column {
                visible: modelData.enabled
                spacing: 6
                Button {
                    id: pw
                    anchors.horizontalCenter: parent.horizontalCenter
                    implicitWidth: 64
                    implicitHeight: 64
                    onClicked: modelData.action()
                    Accessible.name: modelData.label
                    contentItem: Image { source: modelData.icon; sourceSize: Qt.size(36, 36); fillMode: Image.PreserveAspectFit; horizontalAlignment: Image.AlignHCenter; verticalAlignment: Image.AlignVCenter }
                    background: Rectangle {
                        radius: 18
                        color: pw.down ? "#363636" : (pw.hovered ? "#2A2A2A" : root.surface)
                        border.color: pw.activeFocus || pw.hovered ? root.primary : "#484848"
                        border.width: 3
                        Rectangle { z: -1; x: 4; y: 4; width: parent.width; height: parent.height; radius: parent.radius; color: root.ink }
                    }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: modelData.label
                    color: root.txt
                    style: Text.Outline
                    styleColor: root.ink
                    font.family: "Nunito"
                    font.weight: Font.Bold
                    font.pixelSize: 14
                }
            }
        }
    }

    function login() {
        message.text = root.labels[7]
        message.color = root.dim
        sddm.login(user.currentText, password.text, root.sessionIndex)
    }

    Component.onCompleted: password.forceActiveFocus()
}
