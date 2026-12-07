import AppKit
import SceneKit
import simd

/// `Pulli --trailer-art DIR`: the launch trailer's 3D shots as transparent PNG sequences, from the
/// app's own phone and cable (video/README.md). Frames only: the trailer's timeline places them.
@MainActor
enum TrailerArt {
    private static let renderer = SCNRenderer(device: MTLCreateSystemDefaultDevice(), options: nil)

    static func render(to folder: URL) {
        _ = NSApplication.shared
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        renderTurn(to: folder)
        renderPull(to: folder, name: "pull", count: 60, screen: { $0 < 0.3 ? .photos : .pause })
        renderStills(to: folder)
        print("wrote trailer art to \(folder.path)")
    }

    /// The art of the copy screens, on its own: the phone at each stage and the finished disc.
    private static func renderStills(to folder: URL) {
        let size = CGSize(width: 1500, height: 1594)
        let blue = PhoneModel.scene(PhoneModel.Key(palette: .blue, cable: .plugged))
        PhoneModel.show(PhoneModel.screenImage(palette: .blue, screen: .photos, reveal: 1), in: blue)
        write(blue, size: size, to: folder, name: "phone-blue")
        let amber = PhoneModel.scene(PhoneModel.Key(palette: .amber, cable: .unplugged))
        PhoneModel.show(PhoneModel.screenImage(palette: .amber, screen: .pause, reveal: 1), in: amber)
        write(amber, size: size, to: folder, name: "phone-amber")
        let stuck = PhoneModel.scene(PhoneModel.Key(palette: .amber, cable: .plugged))
        PhoneModel.show(PhoneModel.screenImage(palette: .amber, screen: .pause, reveal: 1), in: stuck)
        write(stuck, size: size, to: folder, name: "phone-amber-plugged")
        write(GemModel.scene(GemModel.Key(form: .disc, palette: .green, symbol: "checkmark", face: true), drifting: false),
              size: CGSize(width: 1200, height: 1200), to: folder, name: "gem-done")
    }

    /// The phone turns toward you out of the dark while its photos light up. No cable yet.
    private static func renderTurn(to folder: URL) {
        let count = 120
        let key = PhoneModel.Key(palette: .blue, cable: .none)
        let size = CGSize(width: 2400, height: 2400)
        for index in 0..<count {
            let t = Double(index) / Double(count - 1)
            let eased = 1 - pow(1 - t, 3)
            let scene = PhoneModel.scene(key)
            let reveal = min(1, max(0.02, (t - 0.3) / 0.6))
            PhoneModel.show(PhoneModel.screenImage(palette: .blue, screen: .photos, reveal: reveal), in: scene)
            let subject = scene.rootNode.childNode(withName: "subject", recursively: true)
            subject?.eulerAngles = SCNVector3(CGFloat(-0.06 - 0.1 * (1 - eased)), CGFloat(-1.15 + 1.53 * eased), 0)
            write(scene, size: size, to: folder, name: String(format: "turn-%03d", index))
        }
    }

    /// The cable is pulled out of the port: straight down, then it drops to the desk, close up.
    private static func renderPull(to folder: URL, name: String, count: Int, screen: (Double) -> PhoneArt.Screen) {
        let plugged = resampled([SIMD3(0, -149, 0), SIMD3(0, -162, 3)]
            + PhoneModel.coil(center: SIMD3(10, -176, 28), radius: 30, from: .pi, turns: 2.25, spread: 24) + exit)
        let rest = simd_normalize(SIMD3<Double>(0.48, 0.7, 0.53))
        let restBack = SIMD3<Double>(-40, -160, 30) - PhoneModel.plugLength * rest
        let unplugged = resampled([restBack, restBack - 10 * rest, SIMD3(-50, -199, 24), SIMD3(-20, -196, 46)]
            + PhoneModel.coil(center: SIMD3(10, -176, 28), radius: 30, from: 1.5 * .pi, turns: 2, spread: 24) + exit)
        let size = CGSize(width: 3840, height: 2160)
        let visible: CGFloat = 2.5
        for index in 0..<count {
            let t = Double(index) / Double(count - 1)
            let art = SCNNode()
            let key = PhoneModel.Key(palette: .blue, cable: .none)
            art.addChildNode(PhoneModel.subject(key))
            art.addChildNode(cable(t, plugged: plugged, unplugged: unplugged, rest: rest, restBack: restBack))
            let scene = Studio.scene(subject: art, visible: visible, shadowDepth: 0.5)
            let photos = screen(t)
            PhoneModel.show(PhoneModel.screenImage(palette: photos == .pause ? .amber : .blue, screen: photos, reveal: 1), in: scene)
            scene.rootNode.childNode(withName: "camera", recursively: false)?.position.y = -1.02
            write(scene, size: size, to: folder, name: String(format: "\(name)-%03d", index))
        }
    }

    private static let exit = [SIMD3<Double>(86, -182, 68), SIMD3(100, -179, 84)]

    /// The whole cable at `t` of the pull: 0 in the port, 1 lying on the desk.
    private static func cable(_ t: Double, plugged: [SIMD3<Double>], unplugged: [SIMD3<Double>],
                              rest: SIMD3<Double>, restBack: SIMD3<Double>) -> SCNNode {
        let node = SCNNode()
        node.scale = SCNVector3(PhoneModel.unit, PhoneModel.unit, PhoneModel.unit)
        node.position = SCNVector3(0, PhoneModel.lift, 0)
        // Down and toward you, clear of the coils.
        let out = SIMD3<Double>(-20, -176, 34)
        let up = SIMD3<Double>(0, 1, 0)
        let back: SIMD3<Double>
        let toward: SIMD3<Double>
        let settle: Double
        if t < 0.28 {
            let pull = pow(t / 0.28, 2.2)
            back = simd_mix(plugged[0], out, SIMD3(repeating: pull))
            toward = up
            settle = 0
        } else {
            let fall = (t - 0.28) / 0.72
            // It drops, bounces once on the desk, and lies still.
            let bounce = fall < 0.55 ? pow(fall / 0.55, 2) : 1 - 0.14 * sin((fall - 0.55) / 0.45 * .pi) * (1 - fall) * 2
            settle = bounce
            back = simd_mix(out, restBack, SIMD3(repeating: bounce))
            toward = simd_normalize(simd_mix(up, rest, SIMD3(repeating: bounce)))
        }
        let base = zip(plugged, unplugged).map { simd_mix($0, $1, SIMD3(repeating: settle)) }
        let offset = back - base[0]
        let curve = base.enumerated().map { $1 + offset * exp(-Double($0) / 36) }
        let lead = SCNNode(geometry: Studio.tube(curve, radius: 4))
        lead.geometry?.materials = [PhoneModel.cableMaterial]
        node.addChildNode(lead)
        node.addChildNode(PhoneModel.plug(at: back, toward: toward, up: SCNVector3(0, 0, 1)))
        let far = simd_normalize(exit[1] - exit[0])
        node.addChildNode(PhoneModel.plug(at: exit[1], toward: far))
        node.enumerateHierarchy { child, _ in child.castsShadow = false }
        node.addChildNode(PhoneModel.deskShadow(curve + [exit[1] + PhoneModel.plugLength * far]))
        return node
    }

    /// A path as evenly spaced points, always the same number, so two paths can blend.
    private static func resampled(_ path: [SIMD3<Double>], count: Int = 420) -> [SIMD3<Double>] {
        let curve = PhoneModel.spline(path)
        var lengths = [0.0]
        for index in 1..<curve.count { lengths.append(lengths[index - 1] + simd_distance(curve[index - 1], curve[index])) }
        let total = lengths[lengths.count - 1]
        var segment = 1
        return (0..<count).map { index in
            let target = total * Double(index) / Double(count - 1)
            while segment < curve.count - 1, lengths[segment] < target { segment += 1 }
            let span = max(lengths[segment] - lengths[segment - 1], 1e-9)
            return simd_mix(curve[segment - 1], curve[segment], SIMD3(repeating: (target - lengths[segment - 1]) / span))
        }
    }

    private static func write(_ scene: SCNScene, size: CGSize, to folder: URL, name: String) {
        renderer.scene = scene
        renderer.pointOfView = scene.rootNode.childNode(withName: "camera", recursively: false)
        let shot = renderer.snapshot(atTime: 0, with: size, antialiasingMode: .multisampling4X)
        guard let tiff = shot.tiffRepresentation, let png = NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]) else {
            print("could not render \(name)")
            return
        }
        try? png.write(to: folder.appendingPathComponent("\(name).png"))
    }
}
