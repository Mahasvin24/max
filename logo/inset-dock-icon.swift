import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

// Icon Composer exports a tightly masked tile. AppKit needs the surrounding
// transparent canvas that the compiled macOS app icon normally supplies.
let input = URL(fileURLWithPath: CommandLine.arguments[1])
let output = URL(fileURLWithPath: CommandLine.arguments[2])
let size = 1024
let tile = 820
let inset = (size - tile) / 2

guard let source = CGImageSourceCreateWithURL(input as CFURL, nil),
      let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
      let context = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8,
                              bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
    fatalError("Could not open the Dock icon export")
}

context.interpolationQuality = .high
context.draw(image, in: CGRect(x: inset, y: inset, width: tile, height: tile))

guard let rendered = context.makeImage(),
      let destination = CGImageDestinationCreateWithURL(output as CFURL, UTType.png.identifier as CFString, 1, nil) else {
    fatalError("Could not prepare the Dock icon PNG")
}
CGImageDestinationAddImage(destination, rendered, nil)
guard CGImageDestinationFinalize(destination) else {
    fatalError("Could not save the Dock icon PNG")
}
