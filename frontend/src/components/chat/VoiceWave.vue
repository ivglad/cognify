<script setup>
const props = defineProps({
  analyser: {
    type: Object,
    default: null,
  },
  isListening: {
    type: Boolean,
    default: false,
  },
})

const canvasRef = ref(null)
const requestRef = ref(0)
const tickRef = ref(0)

// Height constants
const IDLE_HEIGHT_FACTOR = 0.07
const MAX_HEIGHT_FACTOR = 0.40

// Refs for smoothing
const currentHeightFactorRef = ref(IDLE_HEIGHT_FACTOR)
const currentSharpnessRef = ref(1.0)

// Wave configurations
const WAVES = [
  // Back Wave: Soft Pink/Magenta
  { 
    gradientColor: '232, 121, 249',
    speed: 0.005, 
    amplitudeFactor: 1.1, 
    frequency: 0.6, 
    phaseOffset: 0,
    chaosFactor: 1.1,
    verticalOffset: -25,
  },
  // Middle Wave: Sky Blue/Cyan
  { 
    gradientColor: '56, 189, 248',
    speed: 0.012, 
    amplitudeFactor: 0.9, 
    frequency: 1.2, 
    phaseOffset: 2.5,
    chaosFactor: 0.8,
    verticalOffset: 0,
  },
  // Front Wave: Indigo/Lavender
  { 
    gradientColor: '129, 140, 248',
    speed: 0.008, 
    amplitudeFactor: 0.75, 
    frequency: 1.8, 
    phaseOffset: 5.0,
    chaosFactor: 1.3,
    verticalOffset: 25,
  },
]

const render = () => {
  const canvas = canvasRef.value
  if (!canvas) return

  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const width = canvas.width
  const height = canvas.height
  const centerY = height * 0.55

  ctx.clearRect(0, 0, width, height)
  ctx.globalCompositeOperation = 'multiply'

  let targetHeightFactor = IDLE_HEIGHT_FACTOR

  if (props.analyser && props.isListening) {
    const bufferLength = props.analyser.frequencyBinCount
    const dataArray = new Uint8Array(bufferLength)
    props.analyser.getByteFrequencyData(dataArray)

    let sum = 0
    const range = Math.floor(bufferLength * 0.3)
    for (let i = 0; i < range; i++) {
      sum += dataArray[i]
    }
    const average = sum / range

    const normalizedVol = average / 255
    const audioBoost = normalizedVol * (MAX_HEIGHT_FACTOR - IDLE_HEIGHT_FACTOR) * 1.8
    targetHeightFactor = Math.min(MAX_HEIGHT_FACTOR, IDLE_HEIGHT_FACTOR + audioBoost)
  }

  // Smooth lerp for height transition
  currentHeightFactorRef.value += (targetHeightFactor - currentHeightFactorRef.value) * 0.06

  // Smooth sharpness transition
  const targetSharpness = currentHeightFactorRef.value > IDLE_HEIGHT_FACTOR + 0.05 ? 2.5 : 1.0
  currentSharpnessRef.value += (targetSharpness - currentSharpnessRef.value) * 0.04

  const amplitude = currentHeightFactorRef.value * height

  tickRef.value += 1

  WAVES.forEach((wave) => {
    const rgb = wave.gradientColor
    const waveCenterY = centerY + wave.verticalOffset

    // Vertical gradient for depth effect
    const gradient = ctx.createLinearGradient(0, waveCenterY - amplitude, 0, height)
    gradient.addColorStop(0, `rgba(${rgb}, 0.55)`)
    gradient.addColorStop(0.4, `rgba(${rgb}, 0.2)`)
    gradient.addColorStop(1, `rgba(${rgb}, 0)`)

    ctx.beginPath()
    ctx.fillStyle = gradient

    const points = []

    for (let x = 0; x <= width; x += 2) {
      const xNorm = (x / width) * 2 - 1
      const attenuation = Math.sqrt(Math.max(0, 1 - Math.pow(xNorm, 2)))

      const phase = tickRef.value * wave.speed + wave.phaseOffset

      // Slow chaos fluctuation
      const chaos = Math.sin(tickRef.value * 0.008 * wave.chaosFactor) * 0.3

      // Wave formulation
      const s1 = Math.sin(x * 0.003 * wave.frequency + phase + chaos)
      const s2 = Math.sin(x * 0.008 * wave.frequency * currentSharpnessRef.value + phase * 1.6)
      const s3 = Math.cos(x * 0.022 * wave.frequency * currentSharpnessRef.value + phase * 0.7)

      const detailFactor = Math.min(1, currentHeightFactorRef.value * 3)
      const yOffset = (s1 * 0.5 + (s2 * 0.3 + s3 * 0.2) * detailFactor) 
                      * (amplitude * 0.75) 
                      * wave.amplitudeFactor 
                      * attenuation

      const y = waveCenterY + yOffset - (amplitude * 0.1 * attenuation)
      points.push({ x, y })

      if (x === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    }

    // Close shape for gradient fill
    ctx.lineTo(width, height)
    ctx.lineTo(0, height)
    ctx.closePath()
    ctx.fill()

    // Sharp top line stroke
    ctx.beginPath()
    ctx.strokeStyle = `rgba(${rgb}, 0.18)`
    ctx.lineWidth = 1.2
    points.forEach((p, i) => {
      if (i === 0) ctx.moveTo(p.x, p.y)
      else ctx.lineTo(p.x, p.y)
    })
    ctx.stroke()
  })

  requestRef.value = requestAnimationFrame(render)
}

const resizeCanvas = () => {
  const canvas = canvasRef.value
  if (!canvas) return

  const parent = canvas.parentElement
  if (!parent) return

  canvas.width = parent.clientWidth * window.devicePixelRatio
  canvas.height = parent.clientHeight * window.devicePixelRatio
  canvas.style.width = `${parent.clientWidth}px`
  canvas.style.height = `${parent.clientHeight}px`

  const ctx = canvas.getContext('2d')
  if (ctx) ctx.scale(window.devicePixelRatio, window.devicePixelRatio)
}

onMounted(() => {
  window.addEventListener('resize', resizeCanvas)
  resizeCanvas()
  requestRef.value = requestAnimationFrame(render)
})

onUnmounted(() => {
  window.removeEventListener('resize', resizeCanvas)
  if (requestRef.value) cancelAnimationFrame(requestRef.value)
})

// Watch for analyser/isListening changes to ensure animation runs
watch(
  () => [props.analyser, props.isListening],
  () => {
    // Reset smoothing when starting fresh
    if (!props.isListening) {
      currentHeightFactorRef.value = IDLE_HEIGHT_FACTOR
      currentSharpnessRef.value = 1.0
    }
  },
)
</script>

<template>
  <div class="voice-wave-container">
    <canvas ref="canvasRef" class="voice-wave-canvas" />
  </div>
</template>

<style scoped>
.voice-wave-container {
  position: relative;
  width: 100%;
  height: 100%;
}

.voice-wave-canvas {
  position: absolute;
  inset: 0;
  display: block;
}
</style>

