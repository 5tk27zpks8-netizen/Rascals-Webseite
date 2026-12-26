import { Environment, Lightformer } from '@react-three/drei'

/** Studiolicht ohne externe HDRI: weiche Lichtflächen wie Softboxen, dazu ein Führungslicht mit Schatten. */
export function Studio({ intensity = 1, dark = false }: { intensity?: number; dark?: boolean }) {
  return (
    <>
      <Environment resolution={256} frames={1}>
        <color attach="background" args={[dark ? '#050507' : '#d9dade']} />
        <Lightformer form="rect" intensity={1.7 * intensity} position={[0, 2.2, 3]} scale={[6, 2.5, 1]} />
        <Lightformer form="rect" intensity={1.4 * intensity} position={[-3.5, 0.6, 1]} rotation-y={Math.PI / 2.4} scale={[3, 4, 1]} />
        <Lightformer form="rect" intensity={1.1 * intensity} position={[3.5, 0.4, 0.5]} rotation-y={-Math.PI / 2.4} scale={[3, 4, 1]} />
        <Lightformer form="rect" intensity={0.8 * intensity} position={[0, 1, -4]} rotation-y={Math.PI} scale={[6, 3, 1]} />
        <Lightformer form="rect" intensity={0.3 * intensity} position={[0, -2.5, 0]} rotation-x={-Math.PI / 2} scale={[8, 8, 1]} />
      </Environment>
      <ambientLight intensity={0.12 * intensity} />
      <directionalLight
        position={[1.7, 2.4, 1.8]}
        intensity={1.85 * intensity}
        castShadow
        shadow-mapSize={[1024, 1024]}
        shadow-bias={-0.0004}
        shadow-normalBias={0.01}
        shadow-camera-left={-1}
        shadow-camera-right={1}
        shadow-camera-top={1}
        shadow-camera-bottom={-1}
      />
    </>
  )
}
