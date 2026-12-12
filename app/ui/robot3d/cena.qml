// Robô 3D do aplicativo: modelo importado (modelo/Jarvis.qml), animado pelos pivôs conforme o modo visual.
// Quem manda é o Python (robot_3d.py): ele escreve `relogio` a cada quadro, então não há timer aqui.
// Arrastar gira livremente (qualquer direção); Shift+arrastar inclina; botão direito ou do meio move; a roda aproxima;
// o botão no canto (ou dois cliques) volta ao início.
import QtQuick
import QtQuick3D
import QtQuick3D.Helpers

Item {
    id: raiz

    property string modo: "IDLE"          // IDLE LISTENING THINKING SPEAKING PERSONALITY ALERT HIBERNATING WAKING
    property bool erro: true              // ALERT: true = erro (vermelho), false = offline (âmbar)
    property real atenuacao: 1.0          // escurece com a inatividade
    property real velocidade: 1.0
    property real flutuacao: 1.0
    property real progresso: 1.0          // 0..1 de WAKING e PERSONALITY
    property real relogio: 0
    property real anterior: 0
    property bool pronto: false
    property var nos: ({})
    property var bases: ({})
    property var emissivos: []
    property real angulo_baixo: 0
    property real angulo_alto: 0

    readonly property quaternion inicial: Quaternion.fromAxisAndAngle(Qt.vector3d(0, 1, 0), 25)
    property quaternion orientacao: inicial
    property real distancia: 390
    property real deslocaX: 0
    property real deslocaY: 0
    readonly property bool fora_do_inicio: distancia !== 390 || deslocaX !== 0 || deslocaY !== 0 || orientacao !== inicial

    signal tocado()
    signal falhou(string motivo)

    // gira sempre em torno dos eixos da TELA: arrastar para a direita gira para a direita em qualquer posição
    function girarModelo(graus, eixo) { orientacao = Quaternion.fromAxisAndAngle(eixo, graus).times(orientacao).normalized() }
    function arrastar(dx, dy) {
        girarModelo(dx * 0.45, Qt.vector3d(0, 1, 0))
        girarModelo(dy * 0.45, Qt.vector3d(1, 0, 0))
    }
    function inclinar(dx) { girarModelo(-dx * 0.45, Qt.vector3d(0, 0, 1)) }
    function aproximar(passos) { distancia = Math.max(290, Math.min(640, distancia - passos * 30)) }
    function mover_vista(dx, dy) {  // o robô acompanha o cursor; o limite impede perdê-lo de vista
        const mm = 2 * distancia * Math.tan(15 * Math.PI / 180) / Math.max(1, Math.min(width, height))
        deslocaX = Math.max(-150, Math.min(150, deslocaX - dx * mm))
        deslocaY = Math.max(-150, Math.min(150, deslocaY + dy * mm))
    }
    function reposicionar() { orientacao = inicial; distancia = 390; deslocaX = 0; deslocaY = 0 }

    function percorrer(no, visitar) {
        visitar(no)
        for (let i = 0; i < no.children.length; ++i) percorrer(no.children[i], visitar)
    }

    function preparar(modelo) {
        const achados = {}, guardados = {}, materiais = []
        percorrer(modelo, function (n) {
            if (n.objectName && n.position !== undefined) {  // materiais também têm nome, mas não têm posição
                achados[n.objectName] = n
                guardados[n.objectName] = { p: Qt.vector3d(n.position.x, n.position.y, n.position.z),
                                            r: Qt.vector3d(n.eulerRotation.x, n.eulerRotation.y, n.eulerRotation.z) }
            }
            const lista = n.materials
            if (lista) for (let i = 0; i < lista.length; ++i) {
                const m = lista[i], e = m.emissiveFactor
                if (e && (e.x + e.y + e.z) > 0 && !materiais.some(x => x.m === m))
                    materiais.push({ m: m, base: Qt.vector3d(e.x, e.y, e.z) })
            }
        })
        nos = achados; bases = guardados; emissivos = materiais; pronto = true
    }

    function girar(nome, x, y, z) {
        const n = nos[nome], b = bases[nome]
        if (n) n.eulerRotation = Qt.vector3d(b.r.x + x, b.r.y + y, b.r.z + z)
    }

    function mover(nome, dy) {
        const n = nos[nome], b = bases[nome]
        if (n) n.position = Qt.vector3d(b.p.x, b.p.y + dy, b.p.z)
    }

    onRelogioChanged: {
        const dt = Math.max(0, Math.min(0.2, relogio - anterior))
        anterior = relogio
        quadro(dt, relogio)
    }

    function quadro(dt, t) {
        if (!pronto) return
        const amp = flutuacao
        let brilho = 0.72 + 0.14 * Math.sin(t * 2 * Math.PI / 3.4)
        let guinada = (0.20 * Math.sin(t * 0.37) + 0.08 * Math.sin(t * 0.91 + 1)) * amp * 57.3 * 0.6
        let arfagem = 0.10 * Math.sin(t * 0.53 + 2) * amp * 57.3 * 0.6
        let rolagem = 0, iris = 0

        if (modo === "LISTENING") { guinada = guinada * 0.5 + 3.4 * Math.sin(t * 2.3); brilho = 0.92 + 0.08 * Math.sin(t * 6) }
        else if (modo === "THINKING") { brilho = 0.78 + 0.17 * Math.sin(t * 3.1) * Math.sin(t * 0.9 + 1); iris = (t * 140) % 360 }
        else if (modo === "SPEAKING") { brilho = 0.62 + 0.38 * Math.pow(Math.abs(Math.sin(t * 7.3) * Math.sin(t * 2.9 + 0.7)), 0.7) }
        else if (modo === "PERSONALITY") {
            rolagem = 6.3 * Math.sin(progresso * Math.PI * 2) * Math.sin(progresso * Math.PI)
            guinada += 10 * Math.sin(progresso * Math.PI)
            brilho = 0.85 + 0.15 * Math.sin(progresso * Math.PI * 3)
        } else if (modo === "ALERT") { brilho = 0.72 + 0.22 * (0.5 + 0.5 * Math.sin(t * 2.4)) }
        else if (modo === "HIBERNATING") { brilho = 0.18 + 0.05 * Math.sin(t) }
        else if (modo === "WAKING") { brilho *= 0.2 + 0.8 * progresso * progresso * (3 - 2 * progresso) }
        if (modo === "IDLE") brilho *= atenuacao

        mover("PIVOT_FLOAT", Math.sin(t * 1.15) * 0.0035 * amp)
        girar("PIVOT_BODY", arfagem, guinada, rolagem)
        girar("PIVOT_IRIS", 0, 0, iris)
        angulo_baixo = (angulo_baixo + dt * 28 * velocidade) % 360
        angulo_alto = (angulo_alto - dt * 45 * velocidade) % 360
        girar("PIVOT_RING_LOWER", 0, angulo_baixo, 0)
        girar("PIVOT_RING_UPPER", 0, angulo_alto, 0)

        const alerta = modo === "ALERT"
        const cor = erro ? Qt.vector3d(1.0, 0.04, 0.02) : Qt.vector3d(1.0, 0.39, 0.01)
        for (let i = 0; i < emissivos.length; ++i) {
            const e = emissivos[i], forca = Math.max(e.base.x, e.base.y, e.base.z) * brilho
            const luz = alerta ? Qt.vector3d(cor.x * forca, cor.y * forca, cor.z * forca)
                               : Qt.vector3d(e.base.x * brilho, e.base.y * brilho, e.base.z * brilho)
            e.m.emissiveFactor = luz
            // a cor base também acompanha: clara e fixa, ela esconderia o escurecimento e lavaria o vermelho
            e.m.baseColor = Qt.rgba(luz.x * 0.2, luz.y * 0.2, luz.z * 0.2, 1)
        }
    }

    View3D {
        anchors.fill: parent
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent  // o fundo é o do app, pintado pelo QQuickWidget
            specularAAEnabled: true
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
            tonemapMode: SceneEnvironment.TonemapModeFilmic
            lightProbe: Texture {
                textureData: ProceduralSkyTextureData {  // reflexos para os metais: sem isso eles ficam pretos
                    skyTopColor: "#9fb4cc"; skyHorizonColor: "#33445c"
                    groundHorizonColor: "#18222f"; groundBottomColor: "#05080d"
                    sunColor: "#d8e8ff"; sunLatitude: 35; sunLongitude: 40
                    textureQuality: ProceduralSkyTextureData.SkyTextureQualityVeryHigh
                }
            }
            probeExposure: 1.6
        }
        PerspectiveCamera {
            position: Qt.vector3d(raiz.deslocaX, -19 + raiz.deslocaY, raiz.distancia); fieldOfView: 30; clipNear: 1; clipFar: 3000
            // o ângulo vale para o lado MENOR da área, senão o robô é cortado em janelas estreitas
            fieldOfViewOrientation: raiz.width < raiz.height ? PerspectiveCamera.Horizontal : PerspectiveCamera.Vertical
        }
        DirectionalLight { eulerRotation: Qt.vector3d(-35, 30, 0); brightness: 1.7 }
        DirectionalLight { eulerRotation: Qt.vector3d(-10, -55, 0); brightness: 0.5; color: "#bcd4ff" }
        DirectionalLight { eulerRotation: Qt.vector3d(15, 160, 0); brightness: 0.9; color: "#38d0ff" }
        DirectionalLight { eulerRotation: Qt.vector3d(55, 10, 0); brightness: 0.35; color: "#8fb8e0" }  // por baixo

        Node {  // gira em torno do MEIO da figura (corpo + base), não do centro da esfera
            position: Qt.vector3d(0, -19, 0)
            rotation: raiz.orientacao
            Node {
                position: Qt.vector3d(0, 19, 0)
                scale: Qt.vector3d(1000, 1000, 1000)  // o modelo está em metros; a cena trabalha em milímetros
                Loader3D {
                    source: "modelo/Jarvis.qml"
                    onStatusChanged: if (status === Loader3D.Error) raiz.falhou("o modelo 3D não carregou")
                    onLoaded: raiz.preparar(item)
                }
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        property point ultimo
        onPressed: (e) => { ultimo = Qt.point(e.x, e.y); raiz.tocado() }
        onPositionChanged: (e) => {
            const dx = e.x - ultimo.x, dy = e.y - ultimo.y
            ultimo = Qt.point(e.x, e.y)
            if (pressedButtons & (Qt.RightButton | Qt.MiddleButton)) raiz.mover_vista(dx, dy)
            else if (e.modifiers & Qt.ShiftModifier) raiz.inclinar(dx)
            else raiz.arrastar(dx, dy)
            raiz.tocado()
        }
        onDoubleClicked: (e) => { if (e.button === Qt.LeftButton) raiz.reposicionar() }
        onWheel: (w) => { raiz.aproximar(w.angleDelta.y / 120); raiz.tocado() }
    }

    Rectangle {  // depois do MouseArea: fica por cima e recebe o clique
        id: restaurar
        objectName: "restaurar"
        anchors { right: parent.right; top: parent.top; margins: 8 }
        width: rotulo.implicitWidth + 22; height: 28; radius: 7
        color: toque.containsMouse ? "#12243a" : "#0a1220"
        border.color: "#1d3550"
        opacity: raiz.fora_do_inicio ? 1.0 : 0.55
        Accessible.role: Accessible.Button
        Accessible.name: "Restaurar a visualização do robô"
        Text { id: rotulo; anchors.centerIn: parent; text: raiz.width < 320 ? "⟲" : "⟲ Restaurar"; color: "#d6e4f2"; font.pixelSize: 12 }
        MouseArea { id: toque; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: raiz.reposicionar() }
    }
}
