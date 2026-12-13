// Scroll story. Coordinates are three.js (Y up, front of the case = +Z).
// explode: partId -> 0..1 (fraction of the part's explode vector). "*" = default.
// focus: parts highlighted in this step.

const card = (kicker, title, body, spec = "") => `
  <div class="card">
    <div class="kicker">${kicker}</div>
    <h2>${title}</h2>
    <p>${body}</p>
    ${spec ? `<div class="spec">${spec}</div>` : ""}
  </div>`;

const OPEN = { glass: 1, chassis: 1 };
const CORE = { ...OPEN, cpu: 1, cooler: 1, fan_rear: 1 };

export const STEPS = [
  {
    title: "Inicio",
    html: `<div class="card"><h1>GE<span>A</span>RS</h1>
      <p>Cómo funciona un ordenador, pieza a pieza. Gira la rueda o desliza para desmontarlo paso a paso y haz clic en cualquier pieza para ver su interior.</p>
      <div class="scroll-hint">scroll</div></div>`,
    explode: {}, cam: [0.95, 0.55, 0.95], target: [0, 0.21, 0], sway: 1,
  },
  {
    title: "Chasis",
    html: card("01 · Estructura", "El chasis",
      "Es el esqueleto. Sostiene cada pieza, guía el aire de delante hacia atrás y aísla los componentes del polvo y la electricidad estática. Lo primero que quitamos es el panel de cristal.",
      "Formato ATX mid-tower · 210 × 450 × 460 mm"),
    explode: { glass: 1 }, focus: ["chassis"], cam: [0.85, 0.42, 0.6], target: [0.02, 0.22, 0],
  },
  {
    title: "Placa base",
    html: card("02 · Conexión", "La placa base",
      "El sistema nervioso. Sus pistas de cobre conectan CPU, memoria, gráfica y almacenamiento. Bajo los disipadores metálicos están los VRM, que transforman los 12 V de la fuente en el voltaje exacto que pide el procesador.",
      "Zócalo CPU · 4 ranuras DIMM · 2 × PCIe x16 · M.2"),
    explode: { ...OPEN }, focus: ["motherboard"], cam: [0.7, 0.4, 0.38], target: [-0.05, 0.28, -0.06],
  },
  {
    title: "CPU",
    html: card("03 · Cerebro", "El procesador",
      "Miles de millones de transistores repiten un ciclo: buscar una instrucción, decodificarla, ejecutarla y guardar el resultado, miles de millones de veces por segundo. La tapa metálica (IHS) reparte el calor del chip.",
      "~5 GHz · 8–16 núcleos · 65–170 W"),
    explode: { ...CORE }, focus: ["cpu"], cam: [0.4, 0.46, 0.14], target: [0.03, 0.35, -0.11],
  },
  {
    title: "Disipador",
    html: card("04 · Temperatura", "El disipador",
      "Los heatpipes de cobre contienen un líquido que se evapora sobre la CPU, sube hasta las aletas, se condensa y vuelve. Así mueven el calor sin piezas móviles; el ventilador solo tiene que llevárselo.",
      "4 heatpipes · 46 aletas · ventilador 120 mm"),
    explode: { ...CORE }, focus: ["cooler"], cam: [0.95, 0.72, 0.38], target: [0.26, 0.5, -0.12],
  },
  {
    title: "RAM",
    html: card("05 · Memoria", "La memoria RAM",
      "El espacio de trabajo a corto plazo. Cientos de veces más rápida que el SSD, pero lo olvida todo al apagar. Con dos módulos la CPU accede en doble canal: el doble de ancho de banda.",
      "2 × 16 GB DDR5 · ~6000 MT/s"),
    explode: { ...CORE, ram_1: 1, ram_2: 1 }, focus: ["ram_1", "ram_2"],
    cam: [0.58, 0.5, 0.28], target: [0.1, 0.36, -0.07],
  },
  {
    title: "GPU",
    html: card("06 · Gráficos", "La tarjeta gráfica",
      "Miles de núcleos pequeños trabajando en paralelo: perfectos para calcular millones de píxeles a la vez, y también para la IA. Habla con la CPU por la ranura PCIe x16 y tiene su propia memoria ultrarrápida.",
      "PCIe 5.0 x16 · 16 GB GDDR · 3 ventiladores"),
    explode: { ...CORE, ram_1: 1, ram_2: 1, gpu: 1 }, focus: ["gpu"],
    cam: [0.78, 0.36, 0.58], target: [0.2, 0.17, -0.05],
  },
  {
    title: "SSD",
    html: card("07 · Almacenamiento", "El SSD NVMe",
      "Memoria flash NAND: guarda los datos aunque no haya corriente. Va enchufado a la placa en el slot M.2 y habla directamente con la CPU por PCIe, a varios gigabytes por segundo.",
      "M.2 2280 · PCIe 4.0 x4 · ~7 GB/s"),
    explode: { ...CORE, ram_1: 1, ram_2: 1, gpu: 1, ssd: 1 }, focus: ["ssd"],
    cam: [0.42, 0.3, 0.26], target: [0.03, 0.19, -0.07],
  },
  {
    title: "Fuente",
    html: card("08 · Energía", "La fuente de alimentación",
      "Convierte la corriente alterna del enchufe en corriente continua estable a 12 V, 5 V y 3,3 V. Su propio ventilador la refrigera, tomando aire por debajo del chasis.",
      "850 W · 80 PLUS Gold · modular"),
    explode: { ...CORE, ram_1: 1, ram_2: 1, gpu: 1, ssd: 1, psu: 1 }, focus: ["psu"],
    cam: [0.8, 0.32, 0.6], target: [0.22, 0.07, -0.12],
  },
  {
    title: "Flujo de aire",
    html: card("09 · Refrigeración", "El flujo de aire",
      "Los tres ventiladores frontales aspiran aire frío; atraviesa el disipador y la gráfica y sale caliente por detrás y por arriba. Meter algo más de aire del que se saca mantiene el polvo fuera.",
      "3 × 120 mm entrada · 1 × 120 mm salida"),
    explode: { glass: 1 }, focus: ["fan_front_1", "fan_front_2", "fan_front_3", "fan_rear"],
    cam: [0.8, 0.4, 0.62], target: [0, 0.24, 0], air: 1, fan: 4,
  },
  {
    title: "Vista completa",
    html: card("10 · Sistema", "Todo junto",
      "Catorce piezas y un solo sistema: la fuente da energía, la placa lo conecta todo, la CPU y la RAM piensan, la GPU dibuja, el SSD recuerda y el aire se lleva el calor.",
      "Haz clic en cualquier pieza para desmontarla"),
    explode: { "*": 1 }, cam: [1.55, 0.95, 1.25], target: [0.1, 0.24, -0.04], sway: 0.6,
  },
  {
    title: "Montaje",
    html: card("11 · Fin", "Y de vuelta a su sitio",
      "Esto es GEARS: un ordenador por dentro. Próximamente: el viaje de un clic, desde el ratón hasta el píxel.",
      `<button class="link" data-goto="0">↑ Volver al principio</button>`),
    explode: {}, cam: [0.95, 0.55, 0.95], target: [0, 0.21, 0], sway: 1,
  },
];

export const PART_INFO = {
  chassis: { short: "Estructura de acero que aloja y ventila todo." },
  glass: { short: "Panel lateral de vidrio templado." },
  motherboard: { short: "Conecta todos los componentes y reparte la energía." },
  cpu: { short: "Ejecuta las instrucciones de los programas." },
  cooler: { short: "Heatpipes + aletas + ventilador: saca el calor de la CPU." },
  ram_1: { short: "Memoria de trabajo volátil, muy rápida." },
  ram_2: { short: "Segundo módulo: doble canal." },
  gpu: { short: "Procesador paralelo para gráficos e IA." },
  ssd: { short: "Almacenamiento flash NVMe, persistente." },
  psu: { short: "Convierte la corriente del enchufe en 12/5/3,3 V." },
  fan_front_1: { short: "Entrada de aire frío." },
  fan_front_2: { short: "Entrada de aire frío." },
  fan_front_3: { short: "Entrada de aire frío." },
  fan_rear: { short: "Salida de aire caliente." },
};
